# Drive bridge verification checkpoint

**Updated:** 2026-12-07 (Asia/Dhaka)  
**State:** Cloudflare read-only bridge deployed; on-demand Colab client verified.

## Verified in this session

- Cloudflare Worker `drive-chatgpt-bridge` is deployed at the URL in `README.md`.
- Cloudflare settings show the required secret bindings and the Drive token KV binding. Secret values are not stored here.
- A fresh Colab runtime authenticated to `GET /api/files` successfully (HTTP 200). This also verified that the Worker could refresh its stored Google OAuth token.
- The current listing returned 32 files/folders and no next-page token.
- Binary download of two HEIC images returned HTTP 200; both were converted to JPEG previews for visual inspection.
- A saved text checkpoint downloaded successfully.
- `colab_client.py` was imported from the GitHub raw URL and tested against the live Worker: it listed all 32 entries, downloaded a text file, and correctly refused to overwrite an existing destination.
- All tests used read-only API calls. No Drive source files were changed, moved, or deleted.

## Durable components

- Cloudflare Worker code and configuration are deployed independently of Colab.
- The encrypted OAuth refresh token is stored in Cloudflare KV.
- Worker secrets remain in Cloudflare Secret bindings.
- Worker source, a reusable Python client, and operating instructions are versioned in this directory.

## Known limitations (do not describe the setup as fully always-on)

1. **Colab sessions are temporary.** Reuse a working runtime/session if available; otherwise create a fresh CPU runtime on demand. Free Colab does not guarantee a fixed runtime lifetime, availability, or idle timeout. Official reference: https://research.google.com/colaboratory/faq.html
2. **No direct Free-plan ChatGPT custom MCP connection is configured.** This workflow currently calls the bridge through the available Colab MCP execution tool. OpenAI's current custom MCP connection documentation lists Business and Enterprise/Edu availability; Pro supports read/fetch permissions. Official reference: https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt
3. The current Worker listing supports `pageSize` (maximum 100) and filename search via `q`, but it does not accept an incoming `pageToken`. The present listing fits on one page; add pagination before the Drive listing grows beyond 100 entries.
4. The download route checks the upstream `Content-Length` against 25 MiB. If an upstream response omits that header, the deployed Worker does not independently enforce a streaming byte cap. The Colab client independently enforces a 25 MiB cap and removes partial local files after failure.
5. Workspace-native Google Docs/Sheets/Slides export is not implemented; the current binary endpoint is intended for ordinary uploaded files such as images, text, PDFs and archives.

## Resume procedure

1. Verify the Cloudflare Worker bindings without reading or exposing secret values.
2. Check for a live Colab runtime/session; reuse it only if it is healthy. Otherwise create a standard CPU runtime (no GPU required for listing/download).
3. Fetch this checkpoint and the Drive auto-resume protocol before resuming a saved image-analysis project.
4. Use `colab_client.py` with the Worker base URL and bearer token supplied privately at runtime. Never commit or print the token.
5. List files before choosing an image. Download only the selected file, convert HEIC/unsupported formats locally, and render the actual pixels for visual analysis.
6. Keep the Drive original read-only. Save derived files separately, and update a checkpoint after meaningful project work.

## Security notes

- The OAuth scope is read-only: `https://www.googleapis.com/auth/drive.readonly`.
- Never commit Google OAuth client secrets, refresh tokens, `TOKEN_ENCRYPTION_KEY`, or `API_BEARER_TOKEN`.
- Do not change `TOKEN_ENCRYPTION_KEY` while the encrypted OAuth token remains in KV; doing so requires fresh Google authorization.
- The Worker exposes no Drive upload, edit, move, or delete endpoint.
