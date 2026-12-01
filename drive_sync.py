"""Reliable Google Drive API v3 transfers for Colab.

Authentication:
  Add the service-account JSON text as the Colab Secret
  GCP_SERVICE_ACCOUNT_JSON and enable notebook access.

No drive.mount()/FUSE is used. Binary files move directly through Drive API
resumable media transfers. SHA-256 is computed locally; Drive's md5Checksum is
used for remote integrity comparison when Drive supplies it.
"""
from __future__ import annotations

import hashlib
import io
import json
import os
import random
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from googleapiclient.http import MediaFileUpload, MediaIoBaseDownload

SCOPES = ["https://www.googleapis.com/auth/drive"]
CHUNK_SIZE = 2 * 1024 * 1024
RETRYABLE_HTTP = {408, 429, 500, 502, 503, 504}


def _sha256(path: str | os.PathLike[str]) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _md5(path: str | os.PathLike[str]) -> str:
    digest = hashlib.md5()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


class DriveSync:
    def __init__(
        self,
        secret_name: str = "GCP_SERVICE_ACCOUNT_JSON",
        max_retries: int = 6,
        base_delay: float = 1.0,
    ):
        self.max_retries = max_retries
        self.base_delay = base_delay
        raw = None

        # Colab Secrets are preferred. Environment fallback supports local tests.
        try:
            from google.colab import userdata
            raw = userdata.get(secret_name)
        except (ImportError, ModuleNotFoundError):
            raw = os.environ.get(secret_name)

        if not raw:
            raise RuntimeError(
                f"Missing Colab Secret {secret_name!r}. Add the service-account "
                "JSON in Colab Secrets and enable notebook access."
            )
        try:
            info = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise RuntimeError(f"{secret_name} is not valid JSON.") from exc

        credentials = service_account.Credentials.from_service_account_info(
            info, scopes=SCOPES
        )
        self.service = build(
            "drive", "v3", credentials=credentials, cache_discovery=False
        )

    def _retry(self, operation: Callable[[], Any]) -> Any:
        for attempt in range(self.max_retries):
            try:
                return operation()
            except HttpError as exc:
                status = getattr(exc.resp, "status", None)
                if status not in RETRYABLE_HTTP or attempt == self.max_retries - 1:
                    raise
            except (TimeoutError, ConnectionError, OSError):
                if attempt == self.max_retries - 1:
                    raise
            delay = min(60.0, self.base_delay * (2 ** attempt))
            time.sleep(delay + random.uniform(0, delay * 0.2))

    @staticmethod
    def _escape_query(value: str) -> str:
        return value.replace("\\", "\\\\").replace("'", "\\'")

    def find_files_by_name(self, filename: str) -> list[dict[str, Any]]:
        escaped = self._escape_query(filename)
        response = self._retry(
            lambda: self.service.files().list(
                q=f"name = '{escaped}' and trashed = false",
                pageSize=100,
                orderBy="modifiedTime desc",
                fields="nextPageToken,files(id,name,mimeType,size,md5Checksum,"
                       "modifiedTime,parents)",
                supportsAllDrives=True,
                includeItemsFromAllDrives=True,
            ).execute()
        )
        files = list(response.get("files", []))
        while response.get("nextPageToken"):
            token = response["nextPageToken"]
            response = self._retry(
                lambda: self.service.files().list(
                    q=f"name = '{escaped}' and trashed = false",
                    pageSize=100,
                    pageToken=token,
                    orderBy="modifiedTime desc",
                    fields="nextPageToken,files(id,name,mimeType,size,md5Checksum,"
                           "modifiedTime,parents)",
                    supportsAllDrives=True,
                    includeItemsFromAllDrives=True,
                ).execute()
            )
            files.extend(response.get("files", []))
        return files

    def get_metadata(self, file_id: str) -> dict[str, Any]:
        return self._retry(
            lambda: self.service.files().get(
                fileId=file_id,
                fields="id,name,mimeType,size,md5Checksum,modifiedTime,parents",
                supportsAllDrives=True,
            ).execute()
        )

    def download_file(
        self, file_id: str, destination: str | os.PathLike[str],
        verify_checksum: bool = True,
    ) -> dict[str, Any]:
        """Download to a temporary sibling, verify, then atomically replace."""
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        meta = self.get_metadata(file_id)

        fd, temporary = tempfile.mkstemp(
            prefix=f".{destination.name}.", suffix=".part", dir=destination.parent
        )
        os.close(fd)
        try:
            request = self.service.files().get_media(
                fileId=file_id, supportsAllDrives=True
            )
            with open(temporary, "wb") as output:
                downloader = MediaIoBaseDownload(
                    output, request, chunksize=CHUNK_SIZE
                )
                done = False
                while not done:
                    _, done = self._retry(downloader.next_chunk)
                output.flush()
                os.fsync(output.fileno())

            actual_size = os.path.getsize(temporary)
            expected_size = int(meta["size"]) if meta.get("size") else None
            if expected_size is not None and actual_size != expected_size:
                raise IOError(
                    f"Size mismatch: Drive={expected_size}, downloaded={actual_size}"
                )

            local_md5 = _md5(temporary)
            remote_md5 = meta.get("md5Checksum")
            md5_verified = None
            if verify_checksum and remote_md5:
                md5_verified = local_md5.lower() == remote_md5.lower()
                if not md5_verified:
                    raise IOError(
                        f"MD5 mismatch for {meta.get('name', file_id)}: "
                        f"Drive={remote_md5}, local={local_md5}"
                    )

            local_sha256 = _sha256(temporary)
            os.replace(temporary, destination)
            return {
                "file_id": meta["id"],
                "filename": meta["name"],
                "size_bytes": actual_size,
                "md5": local_md5,
                "md5_verified_against_drive": md5_verified,
                "sha256_local": local_sha256,
                "downloaded": True,
            }
        finally:
            if os.path.exists(temporary):
                os.remove(temporary)

    def upload_or_update_file(
        self,
        local_path: str | os.PathLike[str],
        drive_filename: str,
        folder_id: str | None = None,
        existing_file_id: str | None = None,
        mime_type: str = "application/octet-stream",
    ) -> dict[str, Any]:
        """Resumable upload; compare local MD5 with Drive's returned MD5."""
        local_path = str(local_path)
        local_md5 = _md5(local_path)
        local_sha256 = _sha256(local_path)
        media = MediaFileUpload(
            local_path, mimetype=mime_type, chunksize=CHUNK_SIZE, resumable=True
        )

        if existing_file_id:
            request = self.service.files().update(
                fileId=existing_file_id,
                media_body=media,
                fields="id,name,size,md5Checksum",
                supportsAllDrives=True,
            )
        else:
            body: dict[str, Any] = {"name": drive_filename}
            if folder_id:
                body["parents"] = [folder_id]
            request = self.service.files().create(
                body=body,
                media_body=media,
                fields="id,name,size,md5Checksum",
                supportsAllDrives=True,
            )

        response = None
        while response is None:
            _, response = self._retry(request.next_chunk)

        remote_md5 = response.get("md5Checksum")
        md5_verified = None
        if remote_md5:
            md5_verified = local_md5.lower() == remote_md5.lower()
            if not md5_verified:
                raise IOError(f"Upload MD5 mismatch for {drive_filename}")

        return {
            "file_id": response["id"],
            "filename": response["name"],
            "size_bytes": int(response.get("size", os.path.getsize(local_path))),
            "md5": local_md5,
            "md5_verified_against_drive": md5_verified,
            "sha256_local": local_sha256,
            "uploaded": True,
        }

    def save_checkpoint(
        self,
        checkpoint: dict[str, Any],
        folder_id: str,
        existing_file_id: str | None = None,
        local_path: str = "/content/checkpoint.json",
    ) -> dict[str, Any]:
        """Write local JSON atomically, then update an existing Drive blob.

        For a personal My Drive folder, an existing user-owned file ID is
        required: standalone service accounts have no Drive storage quota and
        cannot own files. Create the checkpoint through the user's Drive
        account/MCP first, then pass its ID here.
        """
        if not existing_file_id:
            raise ValueError(
                "existing_file_id is required for a service account writing to "
                "personal My Drive. Pre-create checkpoint.json as the user, then "
                "update that existing file. Service accounts cannot own My Drive files."
            )
        data = dict(checkpoint)
        data["last_updated_utc"] = datetime.now(timezone.utc).isoformat()
        target = Path(local_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, temporary = tempfile.mkstemp(
            prefix=f".{target.name}.", suffix=".tmp", dir=target.parent
        )
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as stream:
                json.dump(data, stream, indent=2, ensure_ascii=False)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
        finally:
            if os.path.exists(temporary):
                os.remove(temporary)

        return self.upload_or_update_file(
            local_path=target,
            drive_filename="checkpoint.json",
            folder_id=folder_id,
            existing_file_id=existing_file_id,
            mime_type="application/json",
        )
