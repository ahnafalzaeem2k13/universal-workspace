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


## Verified recovery update — 2026-12-01

The original image transfer problem is solved for the current workflow. The authenticated Workspace Drive connector can relay the binary to the existing Colab session in bounded Base64 chunks; the bytes are decoded and written in Colab, never pasted into the conversation. A previous incomplete local file must not be trusted just because Pillow can open it.

The latest private Drive checkpoint records:
- Original downloaded byte count exactly matched Drive metadata: 4,189,730 bytes.
- SHA-256 was independently computed in Colab and stored in the private checkpoint.
- Pillow integrity verification passed; source is JPEG, 4032 × 3024, RGB.
- Original Drive file was never modified; the incomplete prior local copy was retained separately.
- The source image was visually inspected directly. Manual review supports 56 physical LED lens elements; a small central plastic/screw reflection is not an LED. OpenCV Hough results varied with thresholds and were treated only as a cross-check, not as the final count.
- A numbered 56-marker annotation already exists in Drive, plus a verified-copy title. The private checkpoint stores their exact Drive IDs.

## Reliable binary relay (chat-context safe)

1. Fetch the exact Drive binary using the connected Drive file action.
2. Keep its Base64 payload inside the tool orchestration layer; do not emit it as chat text.
3. Send fixed-size chunks to the existing Colab session, appending decoded bytes to a temporary file.
4. Verify exact expected byte count, SHA-256, image dimensions and Pillow `verify()`.
5. Atomically promote the verified temporary file to the working source path. Preserve any previous unverified local file under a separate name.
6. Return only compact metadata (bytes, hash, dimensions, pass/fail) to ChatGPT.
7. Update the private Drive checkpoint after each completed stage. A new chat resumes from that checkpoint, not from chat history.

## Context-limit resilience

- Keep the private Drive JSON checkpoint authoritative; keep only the resume protocol and reusable code in this public repository.
- Every stage must be idempotent: check the verified output and checkpoint before running it again.
- Tool output should be compact; never return Base64, full directory listings, or long Hough candidate arrays.
- Persist the next action and all exact runtime/session identifiers in the private checkpoint.
- If a conversation ends, open a new one and read the private checkpoint. Do not restart the project or create another Colab runtime if the recorded runtime still exists.


## Deliverable completion — 2026-12-01

The LED-counting recovery milestone is complete:
- Original source: retrieved from Drive, exact byte count verified, SHA-256 recorded in the private checkpoint, and JPEG integrity passed.
- Manual visual audit on the recovered 4032 × 3024 source: **56 physical LED lens elements**. The tiny central plastic/screw reflection is excluded.
- Full-resolution numbered annotation: 4032 × 3024 WebP, 56 labels, uploaded to the same private Drive project folder. Exact Drive ID, byte size and SHA-256 are stored only in the private checkpoint.
- The original Drive source was not modified.
- The prior incomplete 2.1 MB local file remains preserved separately.

The next chat should read the private Drive checkpoint first. It should not repeat the original download, setup, or annotation creation. Optional follow-up is detector improvement and validation against the visually audited 56-count image.
