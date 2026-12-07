# Google Drive → ChatGPT bridge

This folder stores the source and usage notes for the read-only Google Drive bridge deployed as a Cloudflare Worker.

## Architecture

- **Google Drive** is the private source of files.
- **Cloudflare Worker** keeps the Google OAuth refresh token encrypted in KV and exposes authenticated read-only file listing and download endpoints.
- **Colab MCP** is used as an on-demand client to call the Worker, convert supported image formats to JPEG previews, and pass the preview into ChatGPT for visual inspection.
- **GitHub** stores this source code and documentation only. No OAuth client secret, refresh token, encryption key, or API bearer token belongs here.

## Deployed service

- Worker: `drive-chatgpt-bridge`
- Base URL: `https://drive-chatgpt-bridge.ahnafalzaeem2k13-3e5.workers.dev`
- Google OAuth scope: `https://www.googleapis.com/auth/drive.readonly`
- OAuth callback: `https://drive-chatgpt-bridge.ahnafalzaeem2k13-3e5.workers.dev/oauth/callback`
- KV namespace binding: `TOKEN_STORE` (the deployed namespace ID is configured in Cloudflare, not needed by callers).

## Endpoints

| Method | Path | Purpose | Authentication |
|---|---|---|---|
| GET | `/health` | Service status | No |
| GET | `/oauth/start` | Start Google OAuth with PKCE | Browser flow |
| GET | `/oauth/callback` | Complete OAuth and store encrypted refresh token | OAuth state |
| GET | `/api/files?pageSize=1..100&pageToken=...` | List Drive files, newest first, with pagination | Bearer token |
| GET | `/api/files?q=filename` | Search names using Drive `name contains` | Bearer token |
| GET | `/api/files/{fileId}/download` | Download a Drive file (25 MiB configured limit) | Bearer token |

The list endpoint accepts `pageToken` and returns `nextPageToken`; it includes accessible shared-drive items and supports filename search. The download endpoint enforces a 25 MiB cap even when the upstream omits `Content-Length`. It is intended for uploaded/binary files. Google Workspace-native documents may need Drive export support, which is not implemented yet.

## Cloudflare bindings

Non-secret variables:
- `CLIENT_ID`
- `REDIRECT_URI`
- `DRIVE_SCOPE`

Secret bindings (never commit their values):
- `CLIENT_SECRET` — Google OAuth client secret
- `TOKEN_ENCRYPTION_KEY` — base64-encoded 32-byte AES-GCM key
- `API_BEARER_TOKEN` — random 32-byte API authentication token

KV binding:
- `TOKEN_STORE` — holds OAuth state and the encrypted Google refresh token.

**Do not change `TOKEN_ENCRYPTION_KEY` while the existing encrypted refresh token is stored in KV.** Changing it makes the existing token unreadable; a new Google OAuth authorization would then be required.

## Colab client

Install dependencies in a Colab runtime:

```python
!pip -q install requests pillow pillow-heif
```

Set the API base URL and bearer token in the runtime environment, then use `colab_client.py`:

```python
import os
os.environ["DRIVE_BRIDGE_URL"] = "https://drive-chatgpt-bridge.ahnafalzaeem2k13-3e5.workers.dev"
# Supply DRIVE_BRIDGE_TOKEN from a private secret store; never hard-code it in a notebook or commit it.

from colab_client import DriveBridgeClient
bridge = DriveBridgeClient.from_env()
page = bridge.list_files(page_size=100)
for file in page["files"]:
    print(file["name"], file["mimeType"], file.get("modifiedTime"))
```

## Durability and limits

The Cloudflare Worker and encrypted KV record persist independently of Colab. The Colab runtime/session is temporary; the workflow should create or reuse a runtime on demand rather than relying on one session staying alive. Free Colab does not guarantee a fixed runtime lifetime or availability.

ChatGPT's native custom-MCP connection support is plan-limited; this current workflow uses the available Colab MCP execution path instead. This is not a direct, always-on Google Drive connector inside ChatGPT.

## Safety

- Read-only Google Drive scope; no upload, move, edit, or delete routes are exposed.
- All `/api/*` routes require the Worker bearer secret.
- Never paste credentials into conversation, notebooks, source control, or logs.
- Keep source files unchanged; save transformations as new files.
