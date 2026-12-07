# Google Drive ↔ Colab file bridge

This project provides a private file workspace between Google Drive and a temporary Google Colab runtime. ChatGPT can direct file operations through the available Colab MCP execution path without using conversation attachment uploads.

## Architecture

- **Google Drive** is the persistent source and destination for files.
- **Cloudflare Worker** provides authenticated listing, downloads, Workspace exports, folder creation and new-file uploads. The Google refresh token is encrypted in Cloudflare KV.
- **Colab** downloads only selected files, inspects or transforms them, and uploads derived outputs back to Drive. Colab runtimes are temporary.
- **GitHub** stores source code and documentation. Credentials and data files do not belong here.

## Deployed service

- Worker: `drive-chatgpt-bridge`
- Base URL: `https://drive-chatgpt-bridge.ahnafalzaeem2k13-3e5.workers.dev`
- OAuth callback: `https://drive-chatgpt-bridge.ahnafalzaeem2k13-3e5.workers.dev/oauth/callback`
- Requested Google scopes:
  - `https://www.googleapis.com/auth/drive.readonly`
  - `https://www.googleapis.com/auth/drive.file`
- KV binding: `TOKEN_STORE`

**Authorization status:** Cloudflare is configured to request both scopes. The new `drive.file` permission does not become active until the Google account completes the new consent flow at `/oauth/start`. Existing read-only access is preserved if the user declines or Google does not grant every required scope.

## API

All `/api/*` routes require the `Authorization: Bearer ...` header.

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Public service and limits status |
| GET | `/oauth/start` | Start Google OAuth with PKCE |
| GET | `/oauth/callback` | Validate required scopes and save encrypted refresh token |
| GET | `/api/files?pageSize=1..100&pageToken=...` | List files newest-first, with pagination |
| GET | `/api/files?q=filename` | Search file names |
| GET | `/api/files/{id}/download` | Stream a binary file; optional HTTP Range support |
| GET | `/api/files/{id}/export?mimeType=...` | Export a Google Workspace-native file |
| POST | `/api/folders` | Create a new folder |
| POST | `/api/uploads` | Create a resumable new-file upload session |
| PUT | `/api/uploads/{uploadId}` | Send the next sequential upload chunk |
| GET | `/api/uploads/{uploadId}` | Reconcile upload progress after a connection interruption |
| POST | `/api/files/upload` | Multipart upload for small files up to 5 MiB (the client uses this for empty files) |

### Upload behavior

- Resumable uploads accept file types based on the supplied MIME type and are capped at 5 TB per file by this bridge. Google Drive storage quota and service limits still apply.
- Each upload request carries at most 8 MiB. Non-final chunks must be a multiple of 256 KiB.
- Upload session records expire after 24 hours. The Colab client checks the server's committed offset after a failed chunk instead of blindly sending the same chunk again.
- Each upload creates a **new Drive file**. Existing files are never overwritten by these endpoints.
- Creating a child inside a pre-existing folder may require that folder to be accessible to this app. Upload to Drive root if Google rejects the chosen parent folder.
- Downloads are streamed and capped at 1 GiB per request. The Python client writes to a temporary file and only renames it to the destination after a complete download.

### Workspace export

The export endpoint supports PDF, DOCX, XLSX, PPTX, text, CSV, ZIP and selected image formats where Google Drive supports that export for the source file type. Google currently limits each exported file to 10 MB.

## Colab client

Install dependencies:

```python
!pip -q install requests pillow pillow-heif
```

Load `colab_client.py` from this repository into the runtime, then set the bridge URL and bearer token privately (for example, from a private runtime secret). Never hard-code or print the token.

```python
from colab_client import DriveBridgeClient

bridge = DriveBridgeClient.from_env()

# Browse all pages
files = bridge.list_all_files()
for item in files:
    print(item["name"], item["mimeType"], item.get("size"))

# Download without overwriting an existing local file
bridge.download_file("DRIVE_FILE_ID", "/content/input/archive.zip")

# Inspect/process locally, then write a new output file
# bridge.upload_file("/content/output/annotated.jpg")

# Export a Google Doc to PDF
# bridge.export_file("GOOGLE_DOC_ID", "/content/export.pdf")
```

The client also exposes `create_folder()` and `upload_file()`. Uploads resume from the committed server offset after network interruptions. The client does not overwrite an existing local download destination.

## File handling

The bridge transfers arbitrary Drive file bytes; it does not execute uploaded content.

- **APK:** inspect manifest, package metadata, permissions, signing certificate and embedded files statically. Do not install or run untrusted APKs in the file-processing workflow.
- **ZIP:** list and extract with path-traversal, symlink and decompression-size protections.
- **7z:** list archive entries with `py7zr`; extraction is not included in the starter notebook. **RAR:** requires a compatible external tool such as `unrar`/`unar`; no RAR extraction tool is bundled.
- **PDF and Office:** parse supported formats; export Google Docs/Sheets/Slides first.
- **Images:** inspect pixels, convert HEIC when dependencies are present, annotate and save a separate output.
- **Audio/video:** the notebook can inspect basic streams/metadata with `ffprobe` when available; decoding, transcription and frame-by-frame analysis require additional tools/models.
- **Unknown binaries:** transfer and store as bytes; preview depends on a compatible parser.

Processing-library availability is checked in the runtime when needed. This documentation does not claim every codec or archive tool is preinstalled.

## Colab starter notebook

Open the [Drive File Workspace notebook](https://colab.research.google.com/github/ahnafalzaeem2k13/universal-workspace/blob/main/infra/drive-chatgpt-bridge/Drive_File_Workspace.ipynb) in Colab. It installs optional parsers, loads the current client from GitHub, authenticates using a hidden prompt or a Colab Secret, lists files, downloads a selected file for inspection, and uploads a new output file.

The notebook includes metadata/text/PDF/Office/image inspection, ZIP/APK directory listing, optional bounded ZIP extraction (500 MiB total, 2,000 entries, no traversal or symlinks), optional static APK metadata through Androguard, 7z listing, and audio/video metadata through `ffprobe`. RAR extraction depends on an external backend and is not bundled. ZIP extraction is opt-in; APKs are never installed or executed.

## Cloudflare bindings

Non-secret variables:
- `CLIENT_ID`
- `DRIVE_SCOPE`
- `REDIRECT_URI`

Secret bindings (never commit values):
- `CLIENT_SECRET`
- `TOKEN_ENCRYPTION_KEY`
- `API_BEARER_TOKEN`

KV:
- `TOKEN_STORE`

**Do not change `TOKEN_ENCRYPTION_KEY` while the encrypted OAuth refresh token remains in KV.** Changing it makes the stored token unreadable and requires fresh Google authorization.

## Google OAuth scope notes

Google requires OAuth scopes to be declared both in the Cloud Console's Data Access configuration and in the application request. Add `drive.file` to the same OAuth project before approving the new consent. The `drive.file` scope is non-sensitive and limits file access to files created by or explicitly opened/shared with the app; the existing `drive.readonly` scope remains restricted because it can read and download all Drive files. The broad read scope is retained only so the bridge can enumerate and download the user's existing Drive files.

Google recommends resumable upload for large files and interrupted/mobile connections. Non-final chunks must be multiples of 256 KiB. Google Workspace export responses have a 10 MB provider limit, regardless of the Worker download cap.

## Reliability and security

- OAuth uses state and PKCE. The refresh token is encrypted with AES-GCM before it is stored in KV.
- The bearer token protects all API routes. The resumable Google upload URL is stored server-side in KV and is not returned to the client.
- No rename, move, overwrite, or delete endpoints are exposed.
- Original files are preserved by default. Save processed results as separate new files.
- Upload sessions expire automatically after 24 hours; an interrupted upload can be resumed only while the local source and session still exist.
- Colab MCP execution still returns text only. To bridge image pixels into the assistant's visual input without a ChatGPT attachment, the Worker now provides an authenticated preview-link minting route and a short-lived HMAC-signed image relay. Signed links expire after 180 seconds (maximum accepted lifetime 300 seconds), only image MIME types are served, previews are capped at 20 MiB, and responses are marked no-store. The API bearer token is never placed in the URL.

The Worker and KV persist independently of Colab. Free Colab runtime availability and lifetime are not guaranteed.
- This is not a direct, always-on native Google Drive connector inside Free-plan ChatGPT. The current route is Colab MCP → Worker → Google Drive.


## Chat image relay

- Authenticated minting route: `GET /api/files/{id}/preview-link` with the normal bearer header.
- Temporary image route: `GET /preview/{id}?expires=...&signature=...`. The HMAC signature is checked server-side using the API bearer secret; the bearer secret itself is never exposed in the URL.
- Scope is deliberately narrow: image MIME types only, 20 MiB maximum, 180-second links (at most 300 seconds accepted), no-store response headers, no write access, and no changes to Drive originals.
- Verified on 2026-12-07: the preview stream returned the original JPEG bytes (1,552,497 bytes) with matching SHA-256; a tampered signature and an expired link both returned HTTP 403.
- The Colab MCP action itself remains text-only. The assistant workflow can request a small resized JPEG preview through Colab and hand that image data to its visual input path. This is a temporary in-memory handoff; the original file stays in Drive unchanged.


## Assistant image workflow without Colab bearer secrets

For assistant-mediated image tasks, the Worker has a separate capability-ticket path. It uses the Google refresh token already encrypted in Cloudflare KV; the Colab runtime only transfers image bytes and performs processing. The remote Colab MCP session does not need DRIVE_BRIDGE_TOKEN, and ChatGPT attachment upload is not involved.

- The connected Cloudflare API creates a high-entropy task ticket directly in the existing TOKEN_STORE KV namespace with a 120-second TTL.
- GET /assistant/latest-image/{ticket} is restricted to listing Drive files by modifiedTime desc, finding the newest image, and streaming it. It rejects non-images and images over 20 MiB.
- POST /assistant/upload-image/{ticket} accepts only JPEG bytes, up to 5 MiB, and creates a new Drive file with the exact name bound to the ticket. It uses the existing drive.file OAuth permission and has no overwrite, move, or delete behavior.
- Ticket routes do not accept or reveal the API bearer token. Tickets are short-lived and scoped to one action. KV deletion is eventually consistent, so consume-once behavior is best-effort during the brief TTL; the routes remain read-only for retrieval and create-only for upload.
- These routes are for assistant image workflows. The interactive starter notebook's normal DriveBridgeClient still uses its Colab Secret/hidden-prompt setup for general browsing, arbitrary file downloads and the other notebook features.

A verified run on 2026-12-07 retrieved the latest Drive image, edited only the TV display in a separate 4000×2250 JPEG, uploaded that as a new Drive file, and re-downloaded it. The local and Drive-copy SHA-256 digests matched.


## Runtime-expiry-safe assistant retrieval (verified 2026-12-07)

Colab is a **disposable worker**, not the place where Drive authorization or durable state lives.

1. The Google refresh token remains encrypted in Cloudflare KV, bound to the persistent `drive-chatgpt-bridge` Worker.
2. For an assistant image task, the connected Cloudflare API writes a random, action-scoped ticket directly into the existing `TOKEN_STORE` KV namespace. The ticket has a short TTL; no Drive bearer token or Google refresh token is copied into Colab.
3. The Worker consumes the ticket and retrieves the requested Drive image itself. The `file-image` action pins a specific file ID; `latest-image` searches by modified time.
4. The assistant checks for a live Colab MCP runtime and can create a fresh temporary runtime when none is available. The runtime receives only the short-lived ticket URL and image bytes needed for that task. It does not need `DRIVE_BRIDGE_URL`, `DRIVE_BRIDGE_TOKEN`, or a persistent notebook session.
5. If that runtime expires, it can be discarded and recreated; the Cloudflare OAuth connection and Drive authorization remain intact. No manual re-entry of Drive credentials is required for this assistant ticket path.

**Verified:** a newly opened Colab MCP session reported both Drive environment variables absent, then retrieved the exact original `IMG_20261207_170022_HDR.jpg` through a Worker ticket. The response was JPEG, 1,552,497 bytes, 4000×2250; SHA-256 `03945534506c64e6e527905e0ff518f014ba987ada24918ac76b01c05de559b0`. This confirms retrieval did not depend on stored Colab secrets.

**Important selection rule:** `latest-image` means newest modified image, which can select a generated derivative. Use `file-image` with a known original file ID when the source must not be confused with a later output.

**Remaining limit:** this removes the long-lived Colab dependency for Drive access, but the current assistant image-generation tool still cannot accept image bytes returned by the internal file-transfer tools as an edit reference. Do not claim a GPT Image edit of the exact Drive original until a supported image-reference handoff is available.
