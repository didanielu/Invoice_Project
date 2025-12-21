import { API_BASE } from "./config";
import { getIdempotencyKey } from "./idempotency";
import { getTokens } from "./session";

type HttpMethod = "GET" | "POST" | "PUT" | "DELETE";

export async function apiFetch<T = any>(
  path: string,
  options: {
    method?: HttpMethod;
    body?: any;
    requireIdempotency?: boolean;
  } = {}
): Promise<T> {
  const tokens = getTokens();
  const headers: Record<string, string> = {
    "content-type": "application/json",
  };
  if (tokens?.IdToken) {
    headers["Authorization"] = `Bearer ${tokens.IdToken}`;
  }

  const method = options.method || "GET";
  let body = options.body;
  if (options.requireIdempotency && body !== undefined) {
    const key = await getIdempotencyKey(body);
    headers["x-idempotency-key"] = key;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });

  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data?.data?.message || data?.message || "Request failed");
  }
  return data as T;
}
