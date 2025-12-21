import { Tokens } from "./auth";

const KEY = "invoicecodex_tokens";

export function saveTokens(tokens: Tokens) {
  if (typeof window === "undefined") return;
  localStorage.setItem(KEY, JSON.stringify(tokens));
}

export function getTokens(): Tokens | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem(KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as Tokens;
  } catch {
    return null;
  }
}

export function clearTokens() {
  if (typeof window === "undefined") return;
  localStorage.removeItem(KEY);
}
