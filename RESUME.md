# LED counting — cold-start resume

## Roles
- Google Drive is the source of truth for original images, previews and the private runtime checkpoint.
- Google Colab performs image processing and Drive API v3 transfers through `drive_sync.py`.
- GitHub stores versioned code and this resume protocol.
- Each LLM chat is disposable: it reads the current checkpoint and preview, then continues.

## Hard rules
1. Never change or overwrite the original source image.
2. Never use `drive.mount()` for this workflow. Use Drive API v3 resumable transfers.
3. Never paste binary image bytes or large Base64 strings into chat.
4. Keep file IDs, sizes, checksums and timestamps only when returned by live tool output.
5. A locally computed SHA-256 is not a Drive-verified SHA-256. Drive API's `md5Checksum` is compared when available.
6. A working algorithm count is not a visually verified final count. Preserve uncertainty explicitly.
7. Store the live checkpoint in the user's private Google Drive folder; do not commit private Drive IDs to this public repository.
8. Keep service-account credentials only in Colab Secrets as `GCP_SERVICE_ACCOUNT_JSON`; never commit keys or put them in Drive.

## Colab setup
Install dependencies:
```python
!pip -q install google-api-python-client google-auth
```

Add the service-account JSON text as Colab Secret `GCP_SERVICE_ACCOUNT_JSON`, enable notebook access, enable the Drive API in the Google Cloud project, and share only the required project folder with the service-account email. A standalone service account has no Drive storage quota and cannot own files. For this personal My Drive workflow, pre-create output files as the user (for example through Workspace Drive MCP), then pass their existing file IDs to the service account for updates. Use user OAuth instead if the service account must create new files. Personal Gmail accounts cannot create Shared Drives. See Google's [service-account storage guidance](https://developers.google.com/workspace/drive/api/guides/about-shareddrives).

Then:
```python
from drive_sync import DriveSync
ds = DriveSync()
print(ds.find_files_by_name("IMG_8400.JPG"))
# For My Drive checkpoint updates, pass the pre-created checkpoint file ID:
# ds.save_checkpoint(state, folder_id=PROJECT_FOLDER_ID,
#                    existing_file_id=CHECKPOINT_FILE_ID)
```

## Cold-start procedure
1. Read the private Drive `checkpoint.json`.
2. Confirm IDs and metadata with a fresh Drive search/get call.
3. Download only the required source or preview through `DriveSync.download_file`.
4. Process locally in Colab; preserve the original.
5. Upload the annotated copy and checkpoint; record returned IDs and checksum results.
6. Commit code changes and record the actual commit SHA in the private checkpoint.
7. A new chat needs only the checkpoint JSON, a lightweight preview, and the repository URL.

## Current known state
The live checkpoint is authoritative. Do not infer missing IDs, checksums, counts, parameters or commit SHAs from this document.
