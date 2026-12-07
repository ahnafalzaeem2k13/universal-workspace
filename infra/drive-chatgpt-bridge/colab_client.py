"""Small read-only client for the deployed Google Drive Cloudflare Worker.

Set DRIVE_BRIDGE_URL and DRIVE_BRIDGE_TOKEN in the runtime environment.
Never hard-code or print the bearer token.
"""
from __future__ import annotations

import os
import re
import time
from pathlib import Path
from typing import Any

import requests


class DriveBridgeError(RuntimeError):
    """Raised when the bridge returns an HTTP or API error."""


class DriveBridgeClient:
    def __init__(
        self,
        base_url: str,
        token: str,
        *,
        timeout: float = 60.0,
        max_download_bytes: int = 25 * 1024 * 1024,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.max_download_bytes = max_download_bytes
        self.session = requests.Session()
        self.session.headers.update({"Authorization": f"Bearer {token}"})

    @classmethod
    def from_env(cls) -> "DriveBridgeClient":
        base_url = os.environ.get("DRIVE_BRIDGE_URL", "").strip()
        token = os.environ.get("DRIVE_BRIDGE_TOKEN", "").strip()
        if not base_url or not token:
            raise RuntimeError(
                "Set DRIVE_BRIDGE_URL and DRIVE_BRIDGE_TOKEN privately before use."
            )
        return cls(base_url, token)

    def _request(self, method: str, path: str, **kwargs: Any) -> requests.Response:
        url = f"{self.base_url}/{path.lstrip('/')}"
        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = self.session.request(
                    method, url, timeout=self.timeout, **kwargs
                )
                if response.status_code >= 500 and attempt < 2:
                    response.close()
                    time.sleep(0.5 * (2 ** attempt))
                    continue
                if not response.ok:
                    detail = response.text[:1000]
                    raise DriveBridgeError(
                        f"Bridge request failed ({response.status_code}): {detail}"
                    )
                return response
            except requests.RequestException as exc:
                last_error = exc
                if attempt == 2:
                    break
                time.sleep(0.5 * (2 ** attempt))
        raise DriveBridgeError(f"Bridge request failed after 3 attempts: {last_error}")

    def list_files(
        self,
        *,
        page_size: int = 100,
        q: str | None = None,
        page_token: str | None = None,
    ) -> dict:
        """List one Drive page, sorted by newest modified time."""
        if not 1 <= page_size <= 100:
            raise ValueError("page_size must be between 1 and 100")
        params: dict[str, Any] = {"pageSize": page_size}
        if q:
            params["q"] = q
        if page_token:
            params["pageToken"] = page_token
        response = self._request("GET", "/api/files", params=params)
        try:
            data = response.json()
        except ValueError as exc:
            raise DriveBridgeError("Bridge returned invalid JSON for file listing") from exc
        finally:
            response.close()
        if not isinstance(data, dict) or not isinstance(data.get("files"), list):
            raise DriveBridgeError("Bridge response is missing the files array")
        return data

    def list_all_files(
        self,
        *,
        page_size: int = 100,
        q: str | None = None,
        max_pages: int = 1000,
    ) -> list[dict]:
        """Fetch all pages, detecting repeated cursors and enforcing a page cap."""
        if max_pages < 1:
            raise ValueError("max_pages must be at least 1")
        files: list[dict] = []
        page_token: str | None = None
        seen_tokens: set[str] = set()
        for _ in range(max_pages):
            page = self.list_files(
                page_size=page_size, q=q, page_token=page_token
            )
            files.extend(page["files"])
            next_token = page.get("nextPageToken")
            if not next_token:
                return files
            if next_token in seen_tokens:
                raise DriveBridgeError("Drive returned a repeated page token")
            seen_tokens.add(next_token)
            page_token = next_token
        raise DriveBridgeError(
            f"Drive listing exceeded the safety cap of {max_pages} pages"
        )

    def download_file(self, file_id: str, destination: str | Path) -> Path:
        """Download one file atomically; delete partial output on every failure."""
        if not re.fullmatch(r"[A-Za-z0-9_-]+", file_id):
            raise ValueError("Invalid Drive file ID")
        target = Path(destination)
        if target.exists():
            raise FileExistsError(f"Refusing to overwrite existing file: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + ".part")
        response = self._request(
            "GET", f"/api/files/{file_id}/download", stream=True
        )
        written = 0
        try:
            length = response.headers.get("Content-Length")
            if length and int(length) > self.max_download_bytes:
                raise DriveBridgeError("File exceeds the client download limit")
            with partial.open("wb") as output:
                for chunk in response.iter_content(chunk_size=1024 * 1024):
                    if not chunk:
                        continue
                    written += len(chunk)
                    if written > self.max_download_bytes:
                        raise DriveBridgeError("File exceeded the client download limit")
                    output.write(chunk)
                output.flush()
                os.fsync(output.fileno())
            partial.replace(target)
            return target
        except Exception:
            partial.unlink(missing_ok=True)
            raise
        finally:
            response.close()
