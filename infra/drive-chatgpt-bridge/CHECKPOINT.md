# Drive bridge verification checkpoint

**Updated:** 2026-12-07 (Asia/Dhaka)  
**State:** Cloudflare read-only bridge deployed; pagination and download limits tested.

## Verified in this session

- Cloudflare Worker `drive-chatgpt-bridge` is deployed at the URL in `README.md`.
- A safe deployment inherited all three secret bindings; subsequent settings inspection confirmed `API_BEARER_TOKEN`, `CLIENT_SECRET`, and `TOKEN_ENCRYPTION_KEY` remain secret bindings, and the `TOKEN_STORE` KV binding remains attached.
- A fresh Colab runtime authenticated to `GET /api/files` successfully (HTTP 200). This verified that the Worker refreshed its stored Google OAuth token.
- The current listing returned 32 files/folders, no additional page beyond the first 100, and the first item was the newest modified item.
- Pagination was tested with two consecutive 5-item pages: both returned HTTP 200, the second request accepted the first page's `nextPageToken`, and the two page ID sets were disjoint.
- Binary download of two HEIC images returned HTTP 200; both were converted to JPEG previews for visual inspection.
- A saved text checkpoint downloaded successfully.
- `colab_client.py` was imported from GitHub and tested against the live Worker: file listing, download, and overwrite refusal all passed.
- The Worker now enforces the 25 MiB download cap both from `Content-Length` and while reading a response whose length is absent. The >25 MiB rejection branch has not yet been exercised with a large test fixture.
- All tests used read-only API calls. No Drive source files were changed, moved, or deleted.

## Durable components

- Cloudflare Worker code and configuration are deployed independently of Colab.
- The encrypted OAuth refresh token is stored in Cloudflare KV.
- Worker secrets remain in Cloudflare Secret bindings.
- Worker source, a reusable Python client, operating instructions, and this checkpoint are versioned in this directory.

## Known limitations (do not describe the setup as fully always-on)

1. **Colab sessions are temporary.** Reuse a working runtime/session if available; otherwise create a fresh CPU runtime on demand. Free Colab does not guarantee a fixed runtime lifetime, availability, or idle timeout. Official reference: https://research.google.com/colaboratory/faq.html
2. **No direct Free-plan ChatGPT custom MCP connection is configured.** This workflow currently calls the bridge through the available Colab MCP execution tool. OpenAI's current custom MCP connection documentation lists Business and Enterprise/Edu availability; Pro supports read/fetch permissions. Official reference: https://help.openai.com/en/articles/12584461-connecting-custom-mcp-servers-in-chatgpt
3. Workspace-native Google Docs/Sheets/Slides export is not implemented; the current binary endpoint is intended for ordinary uploaded files such as images, text, PDFs and archives.

## Resume procedure

1. Verify the Cloudflare Worker bindings without reading or exposing secret values.
2. Check for a live Colab runtime/session; reuse it only if healthy. Otherwise create a standard CPU runtime (no GPU required for listing/download).
3. Fetch this checkpoint and the Drive auto-resume protocol before resuming a saved image-analysis project.
4. Use `colab_client.py` with the Worker base URL and bearer token supplied privately at runtime. Never commit or print the token.
5. Use `list_all_files()` to enumerate all pages. Download only the selected file, convert HEIC/unsupported formats locally, and render actual pixels for visual analysis.
6. Keep the Drive original read-only. Save derived files separately, and update a checkpoint after meaningful project work.

## Security notes

- OAuth scope: `https://www.googleapis.com/auth/drive.readonly`.
- Never commit Google OAuth client secrets, refresh tokens, `TOKEN_ENCRYPTION_KEY`, or `API_BEARER_TOKEN`.
- Do not change `TOKEN_ENCRYPTION_KEY` while the encrypted OAuth token remains in KV; doing so requires fresh Google authorization.
- The Worker exposes no Drive upload, edit, move, or delete endpoint.
