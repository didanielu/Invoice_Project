import { API_BASE, COGNITO_DOMAIN, CLIENT_ID, HOSTED_UI_CALLBACK } from "./config";

export type Tokens = {
  AccessToken: string;
  IdToken: string;
  RefreshToken?: string;
};

export async function login(username: string, password: string): Promise<Tokens> {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err?.data?.message || "Login failed");
  }
  const body = await res.json();
  return body?.data?.tokens as Tokens;
}

export function hostedUiUrl(identityProvider?: "Google" | "Microsoft") {
  if (!COGNITO_DOMAIN || !CLIENT_ID) return "";
  const params = new URLSearchParams({
    client_id: CLIENT_ID,
    response_type: "code",
    scope: "openid profile email",
    redirect_uri: HOSTED_UI_CALLBACK,
  });
  if (identityProvider) {
    params.set("identity_provider", identityProvider);
  }
  return `https://${COGNITO_DOMAIN}/oauth2/authorize?${params.toString()}`;
}
