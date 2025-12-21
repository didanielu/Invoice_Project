export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE || "https://example.execute-api.amazonaws.com/qa";

export const USER_POOL_ID = process.env.NEXT_PUBLIC_COGNITO_USER_POOL_ID || "";
export const CLIENT_ID = process.env.NEXT_PUBLIC_COGNITO_CLIENT_ID || "";
export const COGNITO_DOMAIN = process.env.NEXT_PUBLIC_COGNITO_DOMAIN || "";
export const HOSTED_UI_CALLBACK =
  process.env.NEXT_PUBLIC_HOSTED_UI_CALLBACK_URL || "http://localhost:3000/auth/callback";
export const IDEMPOTENCY_SECRET = process.env.NEXT_PUBLIC_IDEMPOTENCY_SECRET || "idempotency_secret";
