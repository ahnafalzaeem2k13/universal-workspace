# Drive bridge verification checkpoint

**Updated:** 2026-12-07 (Asia/Dhaka)  
**State:** Final Worker deployment is live; read/list/download regression-tested; Google re-consent for `drive.file` is still required before uploads/folder creation can be used. Colab starter notebook added and syntax-checked.

## Deployed changes

- Latest Cloudflare deployment ID: `7dd79d8cd8c14534a2bc913539a7da87`.

- Cloudflare Worker `drive-chatgpt-bridge` deployed at the URL in `README.md`.
- Google scope configuration now requests both:
  - `https://www.googleapis.com/auth/drive.readonly`
  - `https://www.googleapis.com/auth/drive.file`
- The OAuth callback now checks every requested scope separately. The previous combined-scope comparison bug is fixed.
- Existing Cloudflare secret bindings remain attached: `API_BEARER_TOKEN`, `CLIENT_SECRET`, and `TOKEN_ENCRYPTION_KEY`. The existing `TOKEN_STORE` KV namespace also remains attached.
- The Cloudflare deployment API reported success for the updated Worker.
- New routes deployed: resumable upload session creation, chunk upload, upload-status reconciliation, empty-file multipart upload, new folder creation, and Google Workspace file export.
- Upload sessions keep the Google resumable URL in KV (not in client responses) and expire after 24 hours.
- No rename, move, overwrite, or delete endpoint was added.
- The Python client in `colab_client.py` now supports resumable new-file uploads, folder creation, Workspace exports, bounded streaming downloads and pagination.

## Colab starter notebook

- Notebook includes opt-in ZIP extraction protected by path traversal checks, symlink rejection, a 500 MiB expansion cap and a 2,000-entry cap. It only lists APK contents by default; APK execution is never performed. 7z is listed with `py7zr`; RAR needs a separate backend.
- Image previews render in Colab. Colab MCP execution output remains text-only, but the deployed short-lived signed preview route plus assistant-side in-memory image handoff has now been exercised successfully; no attachment upload is required.

- Added `Drive_File_Workspace.ipynb` with hidden credential input/Colab Secret support, browsing, download, basic format-aware inspection, and resumable upload examples.
- The notebook JSON parsed and all six executable Python code cells compiled in the Colab runtime.

## Current authorization state

Google OAuth authorization is complete. The stored refresh token now grants both required scopes:
- `drive.readonly` — list and download existing Drive files.
- `drive.file` — create folders and new files.

Live Worker health reported `uploadPermission: authorized`. A small test upload completed and was downloaded again successfully. The bridge does not expose rename, move, overwrite, or delete routes.

## Image relay added and verified (2026-12-07)

- Added authenticated `GET /api/files/{id}/preview-link` to mint a 180-second HMAC-signed preview URL.
- Added `GET /preview/{id}` to stream only image MIME types; max 20 MiB. The URL accepts no more than 300 seconds of lifetime, validates the signature, and never includes the API bearer secret.
- Response caching is disabled. This route is read-only and does not modify Drive files.
- Actual signed preview test returned HTTP 200 and `image/jpeg`, 1,552,497 bytes. SHA-256 matched the original file downloaded through the authenticated bridge.
- Altered signature and expired signature tests both returned HTTP 403.
- Colab MCP itself still emits text only. Assistant-side orchestration can resize the downloaded image in Colab and pass a compact in-memory JPEG preview to the assistant's visual input path, without a ChatGPT attachment upload.
- The latest image inspected in this session was `IMG_20261207_170022_HDR.jpg`, 4000×2250 pixels, modified 2026-12-07. Original file remained unchanged.

## Limits and behavior

- Maximum declared upload size: 5 TB per file (5,000,000,000,000 bytes) (Google Drive quota and API limits still apply).
- Maximum chunk request: 8 MiB; non-final chunks must be multiples of 256 KiB.
- Upload session TTL: 24 hours.
- Downloads: 1 GiB maximum per request, with streaming and optional HTTP Range forwarding.
- Each upload creates a **new** Drive file. The bridge does not implement overwrite, rename, move or delete.
- Google Workspace export formats are allowlisted; actual formats depend on the source file type and Google export support.
- RAR/7z/APK processing is done in Colab only when the required safe inspection/extraction tools are available. The bridge itself stores/transfers bytes and does not execute APKs or archive contents.

## Verification performed in this turn

- GitHub source was updated and Worker code passed `node --check` in the Colab runtime.
- Cloudflare's Worker content-only deployment endpoint returned `success: true`, preserving existing Worker configuration, secret bindings, and KV binding. Deployment ID: `6b4c090f7f9f4735b0dd4c7997cd913c`.
- Live health and authenticated Drive API checks remained healthy.
- Upload permission confirmed authorized. Created a small folder `ChatGPT Bridge Test` and uploaded `drive_bridge_upload_test.txt` (77 bytes). Downloaded it again and verified identical SHA-256. These two clearly named test artifacts remain in Drive because the Worker intentionally has no delete endpoint.
- Image preview relay tests: signed preview response HTTP 200, exact original byte count 1,552,497, SHA-256 match; altered signature HTTP 403; expired signature HTTP 403.
- Retrieved and visually inspected the actual latest image from Drive: `IMG_20261207_170022_HDR.jpg`, 1.55 MB, JPEG, 4000×2250. The original Drive image was not changed.
- No existing Drive original was edited, renamed, moved, overwritten, or deleted.

## Resume procedure

1. Complete Google re-consent at `/oauth/start` and confirm the callback grants both scopes.
2. Reuse a live Colab CPU runtime or create one when needed; free runtime availability is not guaranteed.
3. Set `DRIVE_BRIDGE_URL` and `DRIVE_BRIDGE_TOKEN` privately in the runtime. Never paste/print the token or commit it.
4. Import `colab_client.py` from this repository.
5. Test listing first; then create a throwaway test folder and upload a harmless small test file. Verify the file in Drive before using the workflow on real outputs.
6. Use `upload_file()` to upload generated outputs under new names. Keep original files unchanged.
7. Update this checkpoint after a successful live upload test.

## Security notes

- Do not commit Google OAuth client secrets, refresh tokens, `TOKEN_ENCRYPTION_KEY`, or `API_BEARER_TOKEN`.
- Do not rotate `TOKEN_ENCRYPTION_KEY` without planning a new OAuth authorization.
- The Google resumable upload URL is treated as a secret capability and stays in KV.
- Avoid parallel chunks for the same upload. The client sends sequential chunks and reconciles the committed offset after interruption.


## Assistant direct image workflow — no Colab bearer secret (2026-12-07)

- Confirmed the remote Colab MCP runtime cannot read Colab Secrets: userdata.get() returns a TimeoutException stating that secrets can only be fetched when running from the Colab UI. The standard notebook setup remains valid for interactive Colab UI use, but is not the right secret path for remote assistant execution.
- Added two narrowly scoped Worker routes, authenticated by short-lived per-task tickets written to TOKEN_STORE through the connected Cloudflare API:
  - GET /assistant/latest-image/{ticket} — finds the latest Drive image by modifiedTime desc, max 20 MiB, streams the original bytes.
  - POST /assistant/upload-image/{ticket} — accepts JPEG only, max 5 MiB, and creates a new Drive file; no overwrite or destructive operations.
- Existing Google refresh token remains encrypted in Worker KV. These assistant routes do not require DRIVE_BRIDGE_TOKEN in Colab. Colab MCP is used only to transfer image bytes and run local processing.
- Worker source commits: read ticket route 5f67e6bf4b3964eb105e5048a0d1516fef655e68; create-only upload route d0335c4a4ce6615c0d04dcacfe06dab4ec6e756a.
- Final Worker content deployment: 942e8fd5fd234b90a3178077f9c1ae7b. Content-only deployment succeeded and health returned HTTP 200 with uploadPermission authorized.
- Retrieval verification: latest original IMG_20261207_170022_HDR.jpg, JPEG, 1,552,497 bytes, 4000×2250.
- Created separate output IMG_20261207_170022_HDR_christmas_edited.jpg, Drive file ID 1cl-aXKG0iF0xn4Xbam_5DwPlQGeOdyQc, 962,396 bytes, 4000×2250. Drive returned HTTP 201 with a new file ID and webViewLink.
- Re-downloaded the newest Drive image through a fresh read ticket: HTTP 200, 962,396 bytes, SHA-256 ef74478279f359e21ecbf15a1cca89731c98b4af4566d516093c954faf56822c, matching the locally generated output exactly.
- The original Drive image was not modified. The TV display region was composited with a stylized illustrated Christmas scene; all pixels outside the TV screen mask were preserved from the original.
- Ticket caveat: Cloudflare KV deletion is eventually consistent, so consume-once is best-effort within the 120-second TTL. Tickets are random, per-task, action-scoped, and should never be shared.


## Runtime-expiry resilience verification (2026-12-07)

- **Persistent source of truth:** Google OAuth refresh token remains encrypted in Cloudflare KV behind the persistent Worker. It does not depend on a live Colab runtime.
- **Ticket creation:** used the connected Cloudflare API to write an action-scoped, high-entropy read ticket directly into the existing `TOKEN_STORE` KV namespace with a 240-second expiry. No Drive bearer token or Google refresh token was exposed to Colab.
- **Runtime test:** opened a fresh Colab MCP session. Checked `DRIVE_BRIDGE_URL` and `DRIVE_BRIDGE_TOKEN`; both were absent. Despite that, the Worker ticket successfully streamed the exact original Drive image into the temporary runtime.
- **Source pinned:** used the `file-image` action for original file ID `1shkoQIAyKrcXE-VlSUatruUx6um5nKkm`, not `latest-image`, because a newer Christmas derivative already existed and would otherwise win a modified-time sort.
- **Verified original:** `IMG_20261207_170022_HDR.jpg`, JPEG, 4000×2250, 1,552,497 bytes, SHA-256 `03945534506c64e6e527905e0ff518f014ba987ada24918ac76b01c05de559b0`.
- **Result:** Drive retrieval is independent of Colab secrets and any one persistent Colab runtime. A fresh runtime/session can be created for a future task; it only acts as a disposable courier/processor.
- **Boundary:** Colab MCP is still the available binary-transfer path in this assistant environment, so a task needs a live or newly created temporary runtime. Its expiry no longer loses Drive authorization or requires the user to reconnect Drive. GPT Image still cannot consume the internal tool-returned image as an edit reference, so no exact-original GPT Image edit was performed in this verification.

## Resume behavior

1. Use the Cloudflare API connection to mint a short-lived ticket directly in `TOKEN_STORE` for either `latest-image` or `file-image`.
2. Reuse a live Colab MCP runtime when present; otherwise create one automatically.
3. Fetch the Worker ticket URL from the runtime; never put Drive bearer or refresh credentials in the runtime.
4. For a source that must remain the original, pin its Drive file ID rather than choosing newest modified image.
5. If the runtime expires, replace only the runtime/session. Do not reauthorize Google OAuth solely because Colab expired.

