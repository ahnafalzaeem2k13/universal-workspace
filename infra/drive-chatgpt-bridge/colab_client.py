"""Client for the Google Drive Cloudflare Worker.

Set DRIVE_BRIDGE_URL and DRIVE_BRIDGE_TOKEN privately in the Colab runtime.
Never hard-code or print the bearer token.
"""
from __future__ import annotations

import mimetypes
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
        timeout: float = 120.0,
        max_download_bytes: int = 1024 * 1024 * 1024,
    ) -> None:
        if not base_url.startswith("https://"):
            raise ValueError("The bridge URL must use HTTPS")
        if not token or "\n" in token or "\r" in token:
            raise ValueError("A valid private bearer token is required")
        if max_download_bytes < 1:
            raise ValueError("max_download_bytes must be positive")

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

    def close(self) -> None:
        self.session.close()

    def _request(
        self,
        method: str,
        path: str,
        *,
        retries: int | None = None,
        **kwargs: Any,
    ) -> requests.Response:
        method = method.upper()
        url = f"{self.base_url}/{path.lstrip('/')}"
        attempts = retries if retries is not None else (2 if method in {"GET", "HEAD"} else 0)
        if attempts < 0:
            raise ValueError("retries cannot be negative")

        last_error: Exception | None = None
        for attempt in range(attempts + 1):
            try:
                response = self.session.request(
                    method, url, timeout=self.timeout, **kwargs
                )
                if response.status_code >= 500 and attempt < attempts:
                    response.close()
                    time.sleep(0.5 * (2 ** attempt))
                    continue
                if not response.ok:
                    detail = response.text[:1000]
                    response.close()
                    raise DriveBridgeError(
                        f"Bridge request failed ({response.status_code}): {detail}"
                    )
                return response
            except requests.RequestException as exc:
                last_error = exc
                if attempt >= attempts:
                    break
                time.sleep(0.5 * (2 ** attempt))

        raise DriveBridgeError(
            f"Bridge request failed after {attempts + 1} attempt(s): {last_error}"
        )

    @staticmethod
    def _json(response: requests.Response, context: str) -> dict:
        try:
            data = response.json()
        except ValueError as exc:
            raise DriveBridgeError(f"Bridge returned invalid JSON for {context}") from exc
        finally:
            response.close()
        if not isinstance(data, dict):
            raise DriveBridgeError(f"Bridge returned an invalid object for {context}")
        return data

    def list_files(
        self,
        *,
        page_size: int = 100,
        q: str | None = None,
        page_token: str | None = None,
    ) -> dict:
        """List one Drive page, newest modified first."""
        if not 1 <= page_size <= 100:
            raise ValueError("page_size must be between 1 and 100")
        params: dict[str, Any] = {"pageSize": page_size}
        if q:
            params["q"] = q
        if page_token:
            params["pageToken"] = page_token
        data = self._json(self._request("GET", "/api/files", params=params), "file listing")
        if not isinstance(data.get("files"), list):
            raise DriveBridgeError("Bridge response is missing the files array")
        return data

    def list_all_files(
        self,
        *,
        page_size: int = 100,
        q: str | None = None,
        max_pages: int = 1000,
    ) -> list[dict]:
        """Fetch every page; detect repeated cursors and cap total requests."""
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

    def _download_to_path(self, path: str, destination: str | Path) -> Path:
        target = Path(destination)
        if target.exists():
            raise FileExistsError(f"Refusing to overwrite existing file: {target}")
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + ".part")
        if partial.exists():
            raise FileExistsError(f"Refusing to overwrite an existing partial file: {partial}")

        response = self._request("GET", path, stream=True)
        written = 0
        try:
            length = response.headers.get("Content-Length")
            if length and int(length) > self.max_download_bytes:
                raise DriveBridgeError("File exceeds the client download limit")

            with partial.open("xb") as output:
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

    def download_file(self, file_id: str, destination: str | Path) -> Path:
        """Download one binary file atomically; never overwrite the destination."""
        if not re.fullmatch(r"[A-Za-z0-9_-]+", file_id):
            raise ValueError("Invalid Drive file ID")
        return self._download_to_path(
            f"/api/files/{file_id}/download", destination
        )

    def export_file(
        self,
        file_id: str,
        destination: str | Path,
        *,
        mime_type: str = "application/pdf",
    ) -> Path:
        """Export a Google Docs/Sheets/Slides file to a supported format."""
        if not re.fullmatch(r"[A-Za-z0-9_-]+", file_id):
            raise ValueError("Invalid Drive file ID")
        allowed = {
            "application/pdf",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
            "text/plain",
            "text/csv",
            "application/zip",
            "image/png",
            "image/jpeg",
            "image/svg+xml",
        }
        if mime_type not in allowed:
            raise ValueError("Unsupported Google Workspace export MIME type")
        from urllib.parse import quote

        return self._download_to_path(
            f"/api/files/{file_id}/export?mimeType={quote(mime_type, safe='')}",
            destination,
        )

    def create_folder(self, name: str, *, parent_id: str | None = None) -> dict:
        """Create a new Drive folder; it does not move or modify existing files."""
        if not isinstance(name, str) or not name.strip():
            raise ValueError("A non-empty folder name is required")
        if parent_id and not re.fullmatch(r"[A-Za-z0-9_-]+", parent_id):
            raise ValueError("Invalid parent folder ID")
        payload: dict[str, Any] = {"name": name.strip()}
        if parent_id:
            payload["parentId"] = parent_id
        return self._json(
            self._request("POST", "/api/folders", json=payload),
            "folder creation",
        )

    def _upload_status(self, upload_id: str) -> dict:
        return self._json(
            self._request("GET", f"/api/uploads/{upload_id}"),
            "upload status",
        )

    def upload_file(
        self,
        source: str | Path,
        *,
        name: str | None = None,
        parent_id: str | None = None,
        mime_type: str | None = None,
        chunk_size: int = 8 * 1024 * 1024,
    ) -> dict:
        """Create a new Drive file via resumable upload; never overwrites existing files.

        Retries recover the server's committed offset before resending a chunk.
        A failed upload session expires automatically after 24 hours.
        """
        path = Path(source)
        if not path.is_file():
            raise FileNotFoundError(f"Upload source is not a file: {path}")
        if parent_id and not re.fullmatch(r"[A-Za-z0-9_-]+", parent_id):
            raise ValueError("Invalid parent folder ID")
        if chunk_size < 256 * 1024 or chunk_size > 8 * 1024 * 1024:
            raise ValueError("chunk_size must be between 256 KiB and 8 MiB")
        if chunk_size % (256 * 1024) != 0:
            raise ValueError("chunk_size must be a multiple of 256 KiB")

        file_name = name.strip() if name else path.name
        if not file_name:
            raise ValueError("A file name is required")
        total = path.stat().st_size

        if total == 0:
            guessed_type = mime_type or mimetypes.guess_type(file_name)[0] or "application/octet-stream"
            form_data: dict[str, str] = {}
            if parent_id:
                form_data["parentId"] = parent_id
            with path.open("rb") as stream:
                response = self._request(
                    "POST",
                    "/api/files/upload",
                    data=form_data,
                    files={"file": (file_name, stream, guessed_type)},
                    retries=0,
                )
                return self._json(response, "empty-file upload").get("file", {})

        guessed_type = mime_type or mimetypes.guess_type(file_name)[0] or "application/octet-stream"
        metadata: dict[str, Any] = {
            "name": file_name,
            "mimeType": guessed_type,
            "size": total,
        }
        if parent_id:
            metadata["parentId"] = parent_id

        created = self._json(
            self._request("POST", "/api/uploads", json=metadata, retries=0),
            "resumable upload creation",
        )
        upload_id = created.get("uploadId")
        server_chunk_size = int(created.get("chunkSize") or chunk_size)
        chunk_size = min(chunk_size, server_chunk_size)
        if not isinstance(upload_id, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", upload_id):
            raise DriveBridgeError("Bridge did not return a valid upload ID")

        offset = 0
        no_progress_attempts = 0

        with path.open("rb") as stream:
            while offset < total:
                stream.seek(offset)
                chunk = stream.read(min(chunk_size, total - offset))
                if not chunk:
                    raise DriveBridgeError("Unexpected end of local file during upload")

                end = offset + len(chunk) - 1
                headers = {"Content-Range": f"bytes {offset}-{end}/{total}"}

                try:
                    response = self._request(
                        "PUT",
                        f"/api/uploads/{upload_id}",
                        data=chunk,
                        headers=headers,
                        retries=0,
                    )
                    result = self._json(response, "upload chunk")
                except DriveBridgeError as upload_error:
                    # The server may have accepted the chunk before a connection broke.
                    try:
                        status = self._upload_status(upload_id)
                    except DriveBridgeError:
                        raise upload_error
                    if status.get("complete"):
                        return status.get("file") or {}
                    next_offset = int(status.get("nextOffset", offset))
                    if next_offset > offset:
                        offset = next_offset
                        no_progress_attempts = 0
                        continue
                    no_progress_attempts += 1
                    if no_progress_attempts >= 3:
                        raise upload_error
                    time.sleep(0.5 * no_progress_attempts)
                    continue

                if result.get("complete"):
                    return result.get("file") or {}

                next_offset = int(result.get("nextOffset", -1))
                if next_offset <= offset or next_offset > total:
                    status = self._upload_status(upload_id)
                    if status.get("complete"):
                        return status.get("file") or {}
                    next_offset = int(status.get("nextOffset", -1))
                if next_offset <= offset or next_offset > total:
                    raise DriveBridgeError("Upload made no valid forward progress")
                offset = next_offset
                no_progress_attempts = 0

        # A valid non-empty upload should finish on the final chunk.
        status = self._upload_status(upload_id)
        if status.get("complete"):
            return status.get("file") or {}
        raise DriveBridgeError("Upload ended without a completed Drive file")
