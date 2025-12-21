### GET /app/status

- **Auth**: Cognito (IdToken) o cabeceras `x-company-id`/`x-plan-id` si el authorizer lo permite.
- **Respuesta**:
  ```json
  {
    "status": "ok",
    "data": {
      "status": {
        "maintenance": false,
        "maintenance_message": "",
        "force_update": {
          "ios": "1.2.3",
          "android": "2.3.4",
          "web": "2024.12.1"
        }
      },
      "ttl_seconds": 30
    },
    "timestamp": "...",
    "requestid": "..."
  }
  ```
- **Cómo configurarlo**:
  - Por defecto toma env vars (`APP_MAINTENANCE`, `APP_MAINTENANCE_MESSAGE`, `APP_MIN_VERSION_IOS/ANDROID/WEB`).
  - Si existe la tabla `RuntimeConfig-<env>` con el item `{"key": "app_status", "config": {...}, "ttl": 30}`, se usa ese valor sin redeploy.
  - Usa `ttl_seconds` para cachear en el front y refrescar de forma controlada.
