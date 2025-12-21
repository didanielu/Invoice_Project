### GET /feature-flags

- **Auth**: Cognito (IdToken) o encabezados `x-company-id`/`x-plan-id` si aplica.
- **Query**: `names` (opcional, lista separada por comas). Si no se envía, devuelve sólo las flags activas para el contexto.
- **Respuesta**:
  ```json
  {
    "status": "ok",
    "data": {
      "flags": {
        "feature_a": true,
        "feature_b": false
      },
      "ttl_seconds": 10
    },
    "timestamp": "...",
    "requestid": "..."
  }
  ```
- **Cacheo en front**: usa `ttl_seconds` para decidir cuánto tiempo mantener los valores antes de reconsultar.
