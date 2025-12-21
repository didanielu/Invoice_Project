# InvoiceCodex Frontend (Next.js)

Frontend en Next.js para consumir el API de InvoiceCodex.

## Requisitos

- Node 18+
- Variables en `.env.local`:
  - `NEXT_PUBLIC_API_BASE=https://.../qa`
  - `NEXT_PUBLIC_COGNITO_USER_POOL_ID=`
  - `NEXT_PUBLIC_COGNITO_CLIENT_ID=`
  - `NEXT_PUBLIC_COGNITO_DOMAIN=` (para Hosted UI social)
  - `NEXT_PUBLIC_HOSTED_UI_CALLBACK_URL=http://localhost:3000/auth/callback`
  - `NEXT_PUBLIC_IDEMPOTENCY_SECRET=` (solo en dev, si quieres generar x-idempotency-key en el front)

## Scripts

- `npm run dev`
- `npm run build`
- `npm run start`

## Flujo de autenticación

- Login nativo: formulario en `/login` llama a `POST /auth/login` y guarda el `IdToken`.
- Sociales: botones Google/Microsoft redirigen al Hosted UI (requiere configurar dominio y client en Cognito).
- Las mutaciones usan `x-idempotency-key` generada via `POST /idempotency-key` antes de enviar la solicitud.

## Estructura

- `src/pages/login.tsx`: login nativo + botones sociales.
- `src/pages/dashboard.tsx`: ejemplo de consumo de `/users` con token + idempotencia.
- `src/lib/api.ts`: wrapper de fetch con auth y generación de idempotency key.
- `src/lib/auth.ts`: login nativo y construcción de URL de Hosted UI.

## Deploy en Amplify

- Configura variables de entorno anteriores en Amplify.
- Usa `npm ci && npm run build` como comando de build.
