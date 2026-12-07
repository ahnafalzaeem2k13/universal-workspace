const b64url = (bytes) =>
  btoa(String.fromCharCode(...new Uint8Array(bytes)))
    .replace(/\+/g, "-")
    .replace(/\//g, "_")
    .replace(/=+$/, "");

const fromB64url = (value) =>
  Uint8Array.from(
    atob(value.replace(/-/g, "+").replace(/_/g, "/") + "=".repeat((4 - value.length % 4) % 4)),
    (char) => char.charCodeAt(0),
  );

const DRIVE_FILE_SCOPE = "https://www.googleapis.com/auth/drive.file";
const MAX_UPLOAD_BYTES = 5_000_000_000_000;
const MAX_CHUNK_BYTES = 8 * 1024 * 1024;
const MAX_DOWNLOAD_BYTES = 1024 * 1024 * 1024;
const UPLOAD_TTL_SECONDS = 24 * 60 * 60;
const DRIVE_FILE_FIELDS = "id,name,mimeType,size,modifiedTime,webViewLink,parents";

const json = (data, status = 200) =>
  new Response(JSON.stringify(data), {
    status,
    headers: {
      "content-type": "application/json; charset=utf-8",
      "cache-control": "no-store",
      "x-content-type-options": "nosniff",
    },
  });

async function encryptionKey(secret, usages) {
  const raw = Uint8Array.from(atob(secret), (char) => char.charCodeAt(0));
  if (raw.length !== 32) throw new Error("Invalid token-encryption key");
  return crypto.subtle.importKey("raw", raw, "AES-GCM", false, usages);
}

async function seal(value, secret) {
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const key = await encryptionKey(secret, ["encrypt"]);
  const ciphertext = await crypto.subtle.encrypt(
    { name: "AES-GCM", iv },
    key,
    new TextEncoder().encode(JSON.stringify(value)),
  );
  const output = new Uint8Array(12 + ciphertext.byteLength);
  output.set(iv);
  output.set(new Uint8Array(ciphertext), 12);
  return b64url(output);
}

async function unseal(value, secret) {
  const bytes = fromB64url(value);
  if (bytes.length < 29) throw new Error("Invalid stored authorization");
  const key = await encryptionKey(secret, ["decrypt"]);
  const plaintext = await crypto.subtle.decrypt(
    { name: "AES-GCM", iv: bytes.slice(0, 12) },
    key,
    bytes.slice(12),
  );
  return JSON.parse(new TextDecoder().decode(plaintext));
}

async function token(env, requireFileScope = false) {
  const encrypted = await env.TOKEN_STORE.get("google_oauth_tokens");
  if (!encrypted) throw new Error("Google authorization is missing; visit /oauth/start");

  const saved = await unseal(encrypted, env.TOKEN_ENCRYPTION_KEY);
  const granted = new Set((saved.scope || "").split(/\s+/).filter(Boolean));

  if (requireFileScope && !granted.has(DRIVE_FILE_SCOPE)) {
    throw new Error("Upload permission is not authorized yet; visit /oauth/start and approve Drive file access");
  }

  const body = new URLSearchParams({
    client_id: env.CLIENT_ID,
    client_secret: env.CLIENT_SECRET,
    refresh_token: saved.refresh_token,
    grant_type: "refresh_token",
  });

  const response = await fetch("https://oauth2.googleapis.com/token", {
    method: "POST",
    headers: { "content-type": "application/x-www-form-urlencoded" },
    body,
  });
  const data = await response.json();

  if (!response.ok) {
    throw new Error("Google token refresh failed: " + (data.error || response.status));
  }
  return data.access_token;
}

async function driveFetch(path, accessToken, options = {}) {
  const headers = new Headers(options.headers || {});
  headers.set("authorization", "Bearer " + accessToken);
  return fetch("https://www.googleapis.com/drive/v3/" + path, {
    ...options,
    headers,
  });
}

function validFileId(value) {
  return /^[A-Za-z0-9_-]+$/.test(value);
}

async function previewSignature(fileId, expiresAt, secret) {
  const key = await crypto.subtle.importKey(
    "raw",
    new TextEncoder().encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const signature = await crypto.subtle.sign(
    "HMAC",
    key,
    new TextEncoder().encode(fileId + "\n" + String(expiresAt)),
  );
  return b64url(signature);
}

async function verifyPreviewSignature(fileId, expiresAt, signature, secret) {
  try {
    const key = await crypto.subtle.importKey(
      "raw",
      new TextEncoder().encode(secret),
      { name: "HMAC", hash: "SHA-256" },
      false,
      ["verify"],
    );
    return await crypto.subtle.verify(
      "HMAC",
      key,
      fromB64url(signature),
      new TextEncoder().encode(fileId + "\n" + String(expiresAt)),
    );
  } catch {
    return false;
  }
}

async function serveSignedImagePreview(env, fileId, url) {
  const expiresAt = Number(url.searchParams.get("expires"));
  const signature = url.searchParams.get("signature") || "";
  const now = Math.floor(Date.now() / 1000);

  if (
    !Number.isSafeInteger(expiresAt) ||
    expiresAt < now ||
    expiresAt > now + 300 ||
    !signature ||
    !(await verifyPreviewSignature(fileId, expiresAt, signature, env.API_BEARER_TOKEN))
  ) {
    return json({ error: "Preview link is invalid or expired" }, 403);
  }

  const accessToken = await token(env);
  const metadataResponse = await driveFetch(
    "files/" + encodeURIComponent(fileId) + "?fields=id,name,mimeType,size",
    accessToken,
  );
  if (!metadataResponse.ok) return driveError(metadataResponse, "Image metadata lookup failed");

  const metadata = await metadataResponse.json();
  const mimeType = safeMime(metadata.mimeType);
  const size = Number(metadata.size || 0);
  const maxPreviewBytes = 20 * 1024 * 1024;

  if (!mimeType.startsWith("image/")) return json({ error: "Only image files can be previewed" }, 415);
  if (size > maxPreviewBytes) return json({ error: "Image exceeds the 20 MiB preview limit" }, 413);

  const mediaResponse = await driveFetch(
    "files/" + encodeURIComponent(fileId) + "?alt=media",
    accessToken,
  );
  if (!mediaResponse.ok) return driveError(mediaResponse, "Image preview download failed");

  const headers = new Headers({
    "content-type": mimeType,
    "content-disposition": 'inline; filename="preview"',
    "cache-control": "private, no-store, max-age=0",
    "x-content-type-options": "nosniff",
    "cross-origin-resource-policy": "cross-origin",
    "content-security-policy": "default-src 'none'; sandbox",
  });

  if (mediaResponse.headers.get("content-length")) {
    headers.set("content-length", mediaResponse.headers.get("content-length"));
  }

  let total = 0;
  const body = mediaResponse.body
    ? mediaResponse.body.pipeThrough(
        new TransformStream({
          transform(chunk, controller) {
            total += chunk.byteLength;
            if (total > maxPreviewBytes) {
              controller.error(new Error("Image preview exceeded 20 MiB"));
              return;
            }
            controller.enqueue(chunk);
          },
        }),
      )
    : null;

  return new Response(body, { status: 200, headers });
}


async function latestDriveImage(env, accessToken) {
  let pageToken = null;
  for (let page = 0; page < 100; page += 1) {
    const params = new URLSearchParams({
      q: "trashed=false",
      orderBy: "modifiedTime desc",
      pageSize: "100",
      fields: "files(id,name,mimeType,size,modifiedTime),nextPageToken",
      includeItemsFromAllDrives: "true",
      supportsAllDrives: "true",
    });
    if (pageToken) params.set("pageToken", pageToken);

    const response = await driveFetch("files?" + params.toString(), accessToken);
    if (!response.ok) return { response: await driveError(response, "Latest-image search failed") };
    const data = await response.json();
    const file = (data.files || []).find((item) =>
      String(item.mimeType || "").startsWith("image/"),
    );
    if (file) return { file };
    pageToken = data.nextPageToken || null;
    if (!pageToken) return { file: null };
  }
  return { file: null, limitReached: true };
}

async function serveAssistantLatestImage(env, ticket) {
  const key = "assistant_once:" + ticket;
  const raw = await env.TOKEN_STORE.get(key);
  if (!raw) return json({ error: "Assistant read ticket is missing, expired, or already used" }, 403);

  // Consume before touching Drive. KV deletion is eventually consistent, so the
  // high-entropy ticket is also short-lived and restricted to this read-only action.
  await env.TOKEN_STORE.delete(key);

  let grant;
  try {
    grant = JSON.parse(raw);
  } catch {
    return json({ error: "Invalid assistant read ticket" }, 403);
  }
  if (
    !["latest-image", "file-image"].includes(grant?.action) ||
    !Number.isSafeInteger(grant.expiresAt) ||
    grant.expiresAt < Math.floor(Date.now() / 1000) ||
    (grant.action === "file-image" && (typeof grant.fileId !== "string" || !/^[A-Za-z0-9_-]{10,}$/.test(grant.fileId)))
  ) {
    return json({ error: "Assistant read ticket is invalid or expired" }, 403);
  }

  const accessToken = await token(env);
  let file;
  if (grant.action === "file-image") {
    const response = await driveFetch("files/" + encodeURIComponent(grant.fileId) + "?fields=id,name,mimeType,size,modifiedTime", accessToken);
    if (!response.ok) return driveError(response, "Drive image metadata lookup failed");
    file = await response.json();
  } else {
    const found = await latestDriveImage(env, accessToken);
    if (found.response) return found.response;
    if (!found.file) {
      return json({ error: found.limitReached ? "Image search reached its safety page limit" : "No image found in Drive" }, 404);
    }
    file = found.file;
  }
  const mimeType = safeMime(file.mimeType);
  if (!mimeType.startsWith("image/")) return json({ error: "Latest Drive item is not an image" }, 415);
  const size = Number(file.size || 0);
  const maxBytes = 20 * 1024 * 1024;
  if (size > maxBytes) return json({ error: "Latest image exceeds the 20 MiB assistant-transfer limit", size }, 413);

  const response = await driveFetch(
    "files/" + encodeURIComponent(file.id) + "?alt=media",
    accessToken,
  );
  if (!response.ok) return driveError(response, "Latest-image download failed");

  const cleanName = safeName(file.name || "drive-image").replace(/["\\]/g, "_");
  const headers = new Headers({
    "content-type": mimeType,
    "content-disposition": 'inline; filename="' + cleanName + '"; filename*=UTF-8\'\'' + encodeURIComponent(file.name || "drive-image"),
    "cache-control": "private, no-store, max-age=0",
    "x-content-type-options": "nosniff",
    "x-drive-file-id": file.id,
    "x-drive-file-name": encodeURIComponent(file.name || ""),
    "x-drive-modified-time": file.modifiedTime || "",
  });
  if (response.headers.get("content-length")) {
    headers.set("content-length", response.headers.get("content-length"));
  }
  return new Response(response.body, { status: 200, headers });
}


async function serveAssistantImageUpload(request, env, ticket) {
  const key = "assistant_upload:" + ticket;
  const raw = await env.TOKEN_STORE.get(key);
  if (!raw) return json({ error: "Assistant upload ticket is missing, expired, or already used" }, 403);
  await env.TOKEN_STORE.delete(key);

  let grant;
  try {
    grant = JSON.parse(raw);
  } catch {
    return json({ error: "Invalid assistant upload ticket" }, 403);
  }
  if (
    grant?.action !== "upload-image" ||
    !Number.isSafeInteger(grant.expiresAt) ||
    grant.expiresAt < Math.floor(Date.now() / 1000)
  ) {
    return json({ error: "Assistant upload ticket is invalid or expired" }, 403);
  }

  const name = safeName(grant.name || "ChatGPT_edited_image.jpg");
  if (!name || !/\.jpe?g$/i.test(name)) return json({ error: "Only a new JPEG image can be uploaded" }, 400);
  const maxBytes = 5 * 1024 * 1024;
  const declaredLength = Number(request.headers.get("content-length") || 0);
  if (declaredLength < 1 || declaredLength > maxBytes) {
    return json({ error: "Image upload must be between 1 byte and 5 MiB", maxBytes }, 413);
  }

  const bytes = new Uint8Array(await request.arrayBuffer());
  if (bytes.byteLength !== declaredLength || bytes.byteLength > maxBytes) {
    return json({ error: "Image body length is invalid or exceeds 5 MiB" }, 413);
  }

  const accessToken = await token(env, true);
  const form = new FormData();
  form.append("metadata", new Blob([JSON.stringify({ name, mimeType: "image/jpeg" })], { type: "application/json" }));
  form.append("file", new Blob([bytes], { type: "image/jpeg" }), name);
  const response = await fetch(
    "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&supportsAllDrives=true&fields=" +
      encodeURIComponent(DRIVE_FILE_FIELDS),
    {
      method: "POST",
      headers: { authorization: "Bearer " + accessToken },
      body: form,
    },
  );
  if (!response.ok) return driveError(response, "Could not upload the new assistant image");
  return json({ file: await response.json(), createdOnly: true }, 201);
}

function safeName(value) {
  if (typeof value !== "string") return "";
  return value
    .replace(/[\\/\u0000-\u001f\u007f]/g, "_")
    .trim()
    .slice(0, 240);
}

function safeMime(value) {
  if (typeof value !== "string" || value.length > 200 || /[\r\n]/.test(value)) {
    return "application/octet-stream";
  }
  return value || "application/octet-stream";
}

function parseCommittedOffset(response) {
  const range = response.headers.get("range") || "";
  const match = /^bytes=0-(\d+)$/i.exec(range);
  return match ? Number(match[1]) + 1 : 0;
}

async function relayDownload(response, request, maxBytes = MAX_DOWNLOAD_BYTES) {
  const contentLength = Number(response.headers.get("content-length") || 0);
  if (contentLength > maxBytes) {
    await response.body?.cancel();
    return json({ error: "File exceeds the 1 GiB per-request download limit" }, 413);
  }

  const headers = new Headers({
    "cache-control": "no-store",
    "x-content-type-options": "nosniff",
    "content-type": response.headers.get("content-type") || "application/octet-stream",
    "accept-ranges": response.headers.get("accept-ranges") || "bytes",
  });

  for (const name of ["content-length", "content-range"]) {
    const value = response.headers.get(name);
    if (value) headers.set(name, value);
  }

  const disposition = response.headers.get("content-disposition");
  if (disposition) headers.set("content-disposition", disposition);

  let total = 0;
  const body = response.body
    ? response.body.pipeThrough(
        new TransformStream({
          transform(chunk, controller) {
            total += chunk.byteLength;
            if (total > maxBytes) {
              controller.error(new Error("Download exceeded the configured limit"));
              return;
            }
            controller.enqueue(chunk);
          },
        }),
      )
    : null;

  return new Response(body, { status: response.status, headers });
}

async function driveError(response, label) {
  const body = await response.json().catch(() => ({}));
  return json(
    {
      error: label,
      status: response.status,
      details: body.error?.message || body.error_description || "Google Drive request failed",
    },
    response.status === 404 ? 404 : response.status === 403 ? 403 : 502,
  );
}

async function createUploadSession(request, env) {
  const body = await request.json().catch(() => null);
  if (!body || typeof body !== "object") return json({ error: "Expected JSON upload metadata" }, 400);

  const name = safeName(body.name);
  const mimeType = safeMime(body.mimeType);
  const size = Number(body.size);
  const parentId = body.parentId == null ? null : String(body.parentId);

  if (!name) return json({ error: "A valid file name is required" }, 400);
  if (!Number.isSafeInteger(size) || size < 1 || size > MAX_UPLOAD_BYTES) {
    return json({ error: "File size must be between 1 byte and 5 TB" }, 413);
  }
  if (parentId && !validFileId(parentId)) return json({ error: "Invalid parent folder ID" }, 400);

  const accessToken = await token(env, true);
  const metadata = { name, mimeType };
  if (parentId) metadata.parents = [parentId];

  const url =
    "https://www.googleapis.com/upload/drive/v3/files?uploadType=resumable&supportsAllDrives=true&fields=" +
    encodeURIComponent(DRIVE_FILE_FIELDS);

  const response = await fetch(url, {
    method: "POST",
    headers: {
      authorization: "Bearer " + accessToken,
      "content-type": "application/json; charset=UTF-8",
      "x-upload-content-type": mimeType,
      "x-upload-content-length": String(size),
    },
    body: JSON.stringify(metadata),
  });

  if (!response.ok) {
    const detail = await response.text().catch(() => "");
    return json(
      { error: "Could not start Google Drive upload", status: response.status, details: detail.slice(0, 500) },
      response.status === 403 ? 403 : 502,
    );
  }

  const sessionUrl = response.headers.get("location");
  if (!sessionUrl || !sessionUrl.startsWith("https://www.googleapis.com/upload/drive/")) {
    return json({ error: "Google Drive did not return a valid resumable session" }, 502);
  }

  const uploadId = b64url(crypto.getRandomValues(new Uint8Array(24)));
  const record = {
    sessionUrl,
    name,
    mimeType,
    size,
    offset: 0,
    createdAt: new Date().toISOString(),
  };

  await env.TOKEN_STORE.put("drive_upload:" + uploadId, JSON.stringify(record), {
    expirationTtl: UPLOAD_TTL_SECONDS,
  });

  return json(
    {
      uploadId,
      chunkSize: MAX_CHUNK_BYTES,
      nextOffset: 0,
      expiresInSeconds: UPLOAD_TTL_SECONDS,
    },
    201,
  );
}

async function getUploadRecord(env, uploadId) {
  const raw = await env.TOKEN_STORE.get("drive_upload:" + uploadId);
  return raw ? JSON.parse(raw) : null;
}

async function uploadStatus(env, uploadId) {
  const record = await getUploadRecord(env, uploadId);
  if (!record) return json({ error: "Upload session not found or expired" }, 404);

  const response = await fetch(record.sessionUrl, {
    method: "PUT",
    headers: {
      "content-length": "0",
      "content-range": "bytes */" + record.size,
    },
  });

  if (response.status === 308) {
    record.offset = parseCommittedOffset(response);
    await env.TOKEN_STORE.put("drive_upload:" + uploadId, JSON.stringify(record), {
      expirationTtl: UPLOAD_TTL_SECONDS,
    });
    return json({ complete: false, nextOffset: record.offset, size: record.size });
  }

  if (response.status === 200 || response.status === 201) {
    const file = await response.json().catch(() => null);
    await env.TOKEN_STORE.delete("drive_upload:" + uploadId);
    return json({ complete: true, file });
  }

  if (response.status === 404 || response.status === 410) {
    await env.TOKEN_STORE.delete("drive_upload:" + uploadId);
    return json({ error: "Google Drive upload session expired; start a new upload" }, 410);
  }

  const detail = await response.text().catch(() => "");
  return json(
    { error: "Could not resume upload status", status: response.status, details: detail.slice(0, 300) },
    502,
  );
}

async function acceptUploadChunk(request, env, uploadId) {
  const record = await getUploadRecord(env, uploadId);
  if (!record) return json({ error: "Upload session not found or expired" }, 404);

  const contentRange = request.headers.get("content-range") || "";
  const match = /^bytes (\d+)-(\d+)\/(\d+)$/i.exec(contentRange);
  if (!match) return json({ error: "A valid Content-Range header is required" }, 400);

  const start = Number(match[1]);
  const end = Number(match[2]);
  const total = Number(match[3]);
  const chunkLength = end - start + 1;

  if (
    total !== record.size ||
    start !== record.offset ||
    !Number.isSafeInteger(chunkLength) ||
    chunkLength < 1 ||
    chunkLength > MAX_CHUNK_BYTES ||
    end >= total
  ) {
    return json({ error: "Chunk range does not match the current upload offset or size" }, 409);
  }

  const isFinal = end + 1 === total;
  if (!isFinal && chunkLength % (256 * 1024) !== 0) {
    return json({ error: "Non-final chunks must be a multiple of 256 KiB" }, 400);
  }

  const bytes = new Uint8Array(await request.arrayBuffer());
  if (bytes.byteLength !== chunkLength) {
    return json({ error: "Chunk body length does not match Content-Range" }, 400);
  }

  const response = await fetch(record.sessionUrl, {
    method: "PUT",
    headers: {
      "content-length": String(bytes.byteLength),
      "content-range": contentRange,
      "content-type": record.mimeType,
    },
    body: bytes,
  });

  if (response.status === 308) {
    record.offset = parseCommittedOffset(response);
    await env.TOKEN_STORE.put("drive_upload:" + uploadId, JSON.stringify(record), {
      expirationTtl: UPLOAD_TTL_SECONDS,
    });
    return json({ complete: false, nextOffset: record.offset, size: record.size }, 202);
  }

  if (response.status === 200 || response.status === 201) {
    const file = await response.json().catch(() => null);
    await env.TOKEN_STORE.delete("drive_upload:" + uploadId);
    return json({ complete: true, file });
  }

  if (response.status === 404 || response.status === 410) {
    await env.TOKEN_STORE.delete("drive_upload:" + uploadId);
    return json({ error: "Google Drive upload session expired; start a new upload" }, 410);
  }

  const detail = await response.text().catch(() => "");
  return json(
    { error: "Google Drive rejected the upload chunk", status: response.status, details: detail.slice(0, 500) },
    502,
  );
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);



    const assistantUploadMatch = /^\/assistant\/upload-image\/([A-Za-z0-9_-]+)$/.exec(url.pathname);
    if (assistantUploadMatch && request.method === "POST") {
      try {
        return await serveAssistantImageUpload(request, env, assistantUploadMatch[1]);
      } catch (error) {
        return json({ error: "Assistant image upload failed", details: String(error).slice(0, 200) }, 502);
      }
    }

    const assistantLatestMatch = /^\/assistant\/latest-image\/([A-Za-z0-9_-]+)$/.exec(url.pathname);
    if (assistantLatestMatch && request.method === "GET") {
      try {
        return await serveAssistantLatestImage(env, assistantLatestMatch[1]);
      } catch (error) {
        return json({ error: "Assistant image retrieval failed", details: String(error).slice(0, 200) }, 502);
      }
    }

    const publicPreviewMatch = /^\/preview\/([A-Za-z0-9_-]+)$/.exec(url.pathname);
    if (publicPreviewMatch && request.method === "GET") {
      try {
        return await serveSignedImagePreview(env, publicPreviewMatch[1], url);
      } catch (error) {
        return json({ error: "Image preview failed", details: String(error).slice(0, 200) }, 502);
      }
    }

    if (url.pathname === "/health" && request.method === "GET") {
      let uploadAuthorized = false;
      try {
        const encrypted = await env.TOKEN_STORE.get("google_oauth_tokens");
        if (encrypted) {
          const saved = await unseal(encrypted, env.TOKEN_ENCRYPTION_KEY);
          uploadAuthorized = (saved.scope || "").split(/\s+/).includes(DRIVE_FILE_SCOPE);
        }
      } catch {
        uploadAuthorized = false;
      }
      return json({
        ok: true,
        service: "drive-chatgpt-bridge",
        status: "drive-api-ready",
        uploadMode: "resumable",
        uploadPermission: uploadAuthorized ? "authorized" : "authorization-required",
        maxChunkBytes: MAX_CHUNK_BYTES,
        maxUploadBytes: MAX_UPLOAD_BYTES,
        maxDownloadBytesPerRequest: MAX_DOWNLOAD_BYTES,
        destructiveOperations: false,
      });
    }

    if (url.pathname === "/oauth/start" && request.method === "GET") {
      const state = b64url(crypto.getRandomValues(new Uint8Array(32)));
      const verifier = b64url(crypto.getRandomValues(new Uint8Array(32)));
      const challenge = b64url(
        await crypto.subtle.digest("SHA-256", new TextEncoder().encode(verifier)),
      );
      await env.TOKEN_STORE.put("oauth_state:" + state, verifier, { expirationTtl: 600 });

      const authorization = new URL("https://accounts.google.com/o/oauth2/v2/auth");
      authorization.search = new URLSearchParams({
        client_id: env.CLIENT_ID,
        redirect_uri: env.REDIRECT_URI,
        response_type: "code",
        scope: env.DRIVE_SCOPE,
        access_type: "offline",
        prompt: "consent",
        state,
        code_challenge: challenge,
        code_challenge_method: "S256",
      }).toString();
      return Response.redirect(authorization.toString(), 302);
    }

    if (url.pathname === "/oauth/callback" && request.method === "GET") {
      const state = url.searchParams.get("state");
      const code = url.searchParams.get("code");
      const oauthError = url.searchParams.get("error");

      if (oauthError) return json({ error: "Google authorization failed", detail: oauthError }, 400);

      const verifier = state ? await env.TOKEN_STORE.get("oauth_state:" + state) : null;
      if (!verifier || !code) return json({ error: "Invalid or expired OAuth state" }, 400);
      await env.TOKEN_STORE.delete("oauth_state:" + state);

      const body = new URLSearchParams({
        code,
        client_id: env.CLIENT_ID,
        client_secret: env.CLIENT_SECRET,
        redirect_uri: env.REDIRECT_URI,
        grant_type: "authorization_code",
        code_verifier: verifier,
      });

      const response = await fetch("https://oauth2.googleapis.com/token", {
        method: "POST",
        headers: { "content-type": "application/x-www-form-urlencoded" },
        body,
      });
      const data = await response.json();

      if (!response.ok) {
        return json({ error: "Google token exchange failed", reason: data.error || "unknown" }, 502);
      }

      const granted = new Set((data.scope || "").split(/\s+/).filter(Boolean));
      const required = (env.DRIVE_SCOPE || "").split(/\s+/).filter(Boolean);
      if (!data.refresh_token || !required.every((scope) => granted.has(scope))) {
        return json(
          {
            error: "Google did not grant every required scope; existing authorization was preserved",
            missingScopes: required.filter((scope) => !granted.has(scope)),
          },
          403,
        );
      }

      await env.TOKEN_STORE.put(
        "google_oauth_tokens",
        await seal({ refresh_token: data.refresh_token, scope: data.scope }, env.TOKEN_ENCRYPTION_KEY),
      );

      return json({
        ok: true,
        message: "Drive authorization saved",
        granted: required,
        capabilities: ["list", "download", "upload-new-files", "create-folders", "export-workspace-files"],
      });
    }

    if (!url.pathname.startsWith("/api/")) return json({ error: "Not found" }, 404);
    if (!env.API_BEARER_TOKEN) return json({ error: "Private API is not configured" }, 503);

    if ((request.headers.get("authorization") || "") !== "Bearer " + env.API_BEARER_TOKEN) {
      return json({ error: "Unauthorized" }, 401);
    }

    const uploadMatch = /^\/api\/uploads\/([A-Za-z0-9_-]+)$/.exec(url.pathname);
    const previewLinkMatch = /^\/api\/files\/([A-Za-z0-9_-]+)\/preview-link$/.exec(url.pathname);
    const downloadMatch = /^\/api\/files\/([A-Za-z0-9_-]+)\/download$/.exec(url.pathname);
    const exportMatch = /^\/api\/files\/([A-Za-z0-9_-]+)\/export$/.exec(url.pathname);

    try {
      if (url.pathname === "/api/files" && request.method === "GET") {
        const pageSize = Math.max(
          1,
          Math.min(100, Math.floor(Number(url.searchParams.get("pageSize") || 25) || 25)),
        );
        const query = url.searchParams.get("q");
        let driveQuery = "trashed=false";

        if (query) {
          const escaped = query.replace(/\\/g, "\\\\").replace(/'/g, "\\'");
          driveQuery += " and name contains '" + escaped + "'";
        }

        const params = new URLSearchParams({
          q: driveQuery,
          orderBy: "modifiedTime desc",
          pageSize: String(pageSize),
          fields: "files(" + DRIVE_FILE_FIELDS + "),nextPageToken",
          includeItemsFromAllDrives: "true",
          supportsAllDrives: "true",
        });
        const pageToken = url.searchParams.get("pageToken");
        if (pageToken) params.set("pageToken", pageToken);

        const accessToken = await token(env);
        const response = await driveFetch("files?" + params.toString(), accessToken);
        const data = await response.json().catch(() => ({}));
        if (!response.ok) {
          return json(
            { error: "Drive listing failed", status: response.status, details: data.error?.message || "unknown" },
            response.status === 403 ? 403 : 502,
          );
        }
        return json({ files: data.files || [], nextPageToken: data.nextPageToken || null });
      }

      if (url.pathname === "/api/folders" && request.method === "POST") {
        const body = await request.json().catch(() => null);
        const name = safeName(body?.name);
        const parentId = body?.parentId == null ? null : String(body.parentId);
        if (!name) return json({ error: "A valid folder name is required" }, 400);
        if (parentId && !validFileId(parentId)) return json({ error: "Invalid parent folder ID" }, 400);

        const metadata = { name, mimeType: "application/vnd.google-apps.folder" };
        if (parentId) metadata.parents = [parentId];

        const accessToken = await token(env, true);
        const response = await driveFetch(
          "files?supportsAllDrives=true&fields=" + encodeURIComponent(DRIVE_FILE_FIELDS),
          accessToken,
          {
            method: "POST",
            headers: { "content-type": "application/json; charset=UTF-8" },
            body: JSON.stringify(metadata),
          },
        );
        if (!response.ok) return driveError(response, "Could not create Drive folder");
        return json({ folder: await response.json() }, 201);
      }

      if (url.pathname === "/api/uploads" && request.method === "POST") {
        return await createUploadSession(request, env);
      }

      if (uploadMatch && request.method === "GET") {
        return await uploadStatus(env, uploadMatch[1]);
      }

      if (uploadMatch && request.method === "PUT") {
        return await acceptUploadChunk(request, env, uploadMatch[1]);
      }

      if (url.pathname === "/api/files/upload" && request.method === "POST") {
        const form = await request.formData();
        const file = form.get("file");
        if (!(file instanceof File)) return json({ error: "Multipart field 'file' is required" }, 400);
        if (file.size > 5 * 1024 * 1024) return json({ error: "Multipart uploads are limited to 5 MiB; use the resumable upload route for larger files" }, 413);

        const name = safeName(file.name);
        if (!name) return json({ error: "A valid file name is required" }, 400);
        const parentValue = form.get("parentId");
        const parentId = parentValue == null || parentValue === "" ? null : String(parentValue);
        if (parentId && !validFileId(parentId)) return json({ error: "Invalid parent folder ID" }, 400);

        const metadata = { name, mimeType: safeMime(file.type) };
        if (parentId) metadata.parents = [parentId];

        const uploadForm = new FormData();
        uploadForm.append(
          "metadata",
          new Blob([JSON.stringify(metadata)], { type: "application/json" }),
        );
        uploadForm.append("file", file, name);

        const accessToken = await token(env, true);
        const response = await fetch(
          "https://www.googleapis.com/upload/drive/v3/files?uploadType=multipart&supportsAllDrives=true&fields=" +
            encodeURIComponent(DRIVE_FILE_FIELDS),
          {
            method: "POST",
            headers: { authorization: "Bearer " + accessToken },
            body: uploadForm,
          },
        );
        if (!response.ok) return driveError(response, "Could not upload new Drive file");
        return json({ file: await response.json() }, 201);
      }

      if (previewLinkMatch && request.method === "GET") {
        const accessToken = await token(env);
        const metadataResponse = await driveFetch(
          "files/" + encodeURIComponent(previewLinkMatch[1]) + "?fields=id,name,mimeType,size,modifiedTime",
          accessToken,
        );
        if (!metadataResponse.ok) return driveError(metadataResponse, "Image metadata lookup failed");

        const metadata = await metadataResponse.json();
        if (!String(metadata.mimeType || "").startsWith("image/")) {
          return json({ error: "Only image files can receive preview links" }, 415);
        }

        const size = Number(metadata.size || 0);
        if (size > 20 * 1024 * 1024) {
          return json({ error: "Image exceeds the 20 MiB preview limit" }, 413);
        }

        const expiresAt = Math.floor(Date.now() / 1000) + 180;
        const signature = await previewSignature(
          previewLinkMatch[1],
          expiresAt,
          env.API_BEARER_TOKEN,
        );
        return json({
          previewUrl: url.origin + "/preview/" + previewLinkMatch[1] +
            "?expires=" + expiresAt + "&signature=" + encodeURIComponent(signature),
          expiresAt: new Date(expiresAt * 1000).toISOString(),
          name: metadata.name,
          mimeType: metadata.mimeType,
          size,
        });
      }

      if (downloadMatch && request.method === "GET") {
        const accessToken = await token(env);
        const headers = {};
        const requestedRange = request.headers.get("range");
        if (requestedRange && /^bytes=\d*-\d*(,\s*bytes=\d*-\d*)*$/.test(requestedRange)) {
          headers.range = requestedRange;
        }

        const response = await driveFetch(
          "files/" + encodeURIComponent(downloadMatch[1]) + "?alt=media",
          accessToken,
          { headers },
        );
        if (!response.ok) return driveError(response, "Drive download failed");
        return await relayDownload(response, request);
      }

      if (exportMatch && request.method === "GET") {
        const mimeType = url.searchParams.get("mimeType") || "application/pdf";
        const allowed = new Set([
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
        ]);
        if (!allowed.has(mimeType)) return json({ error: "Export format is not allowed" }, 400);

        const accessToken = await token(env);
        const response = await driveFetch(
          "files/" + encodeURIComponent(exportMatch[1]) + "/export?mimeType=" + encodeURIComponent(mimeType),
          accessToken,
        );
        if (!response.ok) return driveError(response, "Google Workspace export failed");
        return await relayDownload(response, request);
      }

      return json({ error: "Not found" }, 404);
    } catch (error) {
      const details = String(error).slice(0, 300);
      const needsScope = details.includes("Upload permission is not authorized yet");
      return json(
        {
          error: needsScope ? "Additional Google Drive authorization required" : "Bridge request failed",
          details,
          ...(needsScope ? { reauthorizationUrl: "/oauth/start" } : {}),
        },
        needsScope ? 403 : 502,
      );
    }
  },
};