# Chat handoff — IMG_8400 LED project

This project has a durable private Drive checkpoint. Treat it as authoritative; chat history is disposable.

## Resume in this order
1. Read Drive checkpoint.json (private project folder) and verify its modified time.
2. Read RESUME.md only if the protocol is needed.
3. Do not repeat completed work. The checkpoint currently records:
   - Original IMG_8400.JPG: 4,189,730 bytes; SHA-256 verified; JPEG 4032×3024 RGB; original untouched.
   - Manual visual audit: 56 physical LED lenses; center screw/plastic reflection excluded.
   - Full-resolution numbered annotation: IMG_8400_LED_annotated_56_fullres.webp, 4032×3024, 56 labels, uploaded to Drive.
   - Existing preview and verified copy are also in Drive.
4. Only continue optional detector improvement if requested or clearly needed.

## Hard context-limit rules
- One tool stage per call; return only status, exact IDs, byte counts, hashes, and the next action.
- Never print Base64, image bytes, full directory listings, long arrays, or full checkpoint JSON into chat.
- Keep binary transfer inside tool orchestration and Colab; chunk it. Never relay image bytes through assistant messages.
- Before any long operation, write a small progress checkpoint to Drive. After each stage, update it with stage, status, outputs, and next action.
- Make every stage idempotent: inspect existing output/checkpoint before doing work.
- Reuse an existing Colab runtime/session. Never create a runtime just because a chat ended. Check runtime/session status first.
- Use a new execution UUID for every Colab session execution; reuse the same UUID only to reattach after a timeout.
- If the conversation is near its limit, stop after writing the checkpoint and provide a short handoff prompt. Do not attempt another large operation.

## New-chat prompt
Resume the IMG_8400 LED project from the private Google Drive checkpoint.json. Do not restart or repeat completed steps. First verify the checkpoint and existing Colab runtime/session with compact outputs only. Preserve the original. Continue only the next incomplete task. Never print Base64, image bytes, full JSON, or large logs into chat. Save a compact Drive checkpoint after each stage and stop safely with a handoff prompt before the conversation limit.