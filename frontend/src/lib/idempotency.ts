import { API_BASE } from "./config";
import { getTokens } from "./session";

const IDEMPOTENCY_SECRET = process.env.NEXT_PUBLIC_IDEMPOTENCY_SECRET || "";

export async function getIdempotencyKey(payload: unknown): Promise<string> {
  // In dev you can generate locally using the shared secret; otherwise fallback to API
  if (IDEMPOTENCY_SECRET) {
    const normalized = normalizeBody(payload);
    const signature = await hmacSha256Hex(normalized, IDEMPOTENCY_SECRET);
    const key = `REQ-${signature.slice(0, 24)}-${crypto.randomUUID()}`;
    return key;
  }

  const tokens = getTokens();
  const headers: Record<string, string> = { "content-type": "application/json" };
  if (tokens?.IdToken) {
    headers["Authorization"] = `Bearer ${tokens.IdToken}`;
  }

  const res = await fetch(`${API_BASE}/idempotency-key`, {
    method: "POST",
    headers,
    body: JSON.stringify(payload ?? {}),
  });
  if (!res.ok) {
    throw new Error(`Failed to get idempotency key: ${res.status}`);
  }
  const data = await res.json();
  return data?.data?.idempotency_key;
}

function normalizeBody(body: any): string {
  if (body === undefined || body === null) return "";
  if (typeof body === "string") {
    return body;
  }
  if (typeof body !== "object") return String(body);
  return JSON.stringify(body, null, 0).replace(/\s+/g, "");
}

async function hmacSha256Hex(message: string, secret: string): Promise<string> {
  const enc = new TextEncoder();
  const key = await crypto.subtle.importKey(
    "raw",
    enc.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"]
  );
  const signature = await crypto.subtle.sign("HMAC", key, enc.encode(message));
  return bufferToHex(signature);
}

function bufferToHex(buffer: ArrayBuffer): string {
  return Array.from(new Uint8Array(buffer))
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}
