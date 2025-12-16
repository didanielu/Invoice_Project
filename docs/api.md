# Contratos API

## Convenciones generales

- Respuestas JSON con `application/json`.
- Errores controlados devuelven `status="error"` y `data.message` con el detalle.
- Todos los endpoints requieren token Cognito (JWT) **excepto** `POST /users`, `/auth/login`, `/auth/logout` y `/health`.
- Los identificadores siguen el formato `COMPANY#<uuid>` y `USER#<uuid>`.
- Todas las respuestas respetan el envoltorio:

```json
{
  "status": "ok",
  "data": {},
  "timestamp": 1710630600.123,
  "requestid": "5415c1b2-..."
}
```

En caso de error `status` será `"error"` y `data` contendrá `{ "message": "<detalle>" }`.

## Compañías

### `POST /companies`
Crea una compañía.

```json
{
  "name": "Acme",
  "fullname": "Acme Corporation",
  "address": {
    "street": "Main 123",
    "city": "CDMX",
    "state": "CDMX",
    "postal_code": "01000",
    "country": "MX"
  },
  "status": "ACTIVE",
  "phone": "+52-55-0000",
  "email": "info@acme.com",
  "logo": "https://.../logo.png"
}
```

### `GET /companies/{companyId}`
Obtiene la compañía específica.

### `PUT /companies/{companyId}`
Actualiza atributos (mismo cuerpo que `POST`, todos opcionales).

### `DELETE /companies/{companyId}`
Elimina lógicamente (se marca `status=DELETED`).

### `GET /companies`
Lista compañías filtrando opcionalmente por `status`.

## Usuarios

### `POST /users` (sin autenticación)
Crea el usuario en Cognito y DynamoDB.

```json
{
  "username": "jperez",
  "name": "Juan",
  "lastname": "Perez",
  "email": "juan@acme.com",
  "phone": "+52-55-2222",
  "status": "PENDING"
}
```

### `GET /users/{userId}`
Devuelve un usuario (incluye metadata `cognito_user_id`, `cognito_status`, `cognito_synced_at`).

### `PUT /users/{userId}`
Actualiza atributos. Cambios de estatus sincronizan Cognito.

### `DELETE /users/{userId}`
Marca `status=DELETED` y opcionalmente deshabilita el usuario en Cognito.

### `GET /users`
Listado simple con filtro por `status`; cada elemento incluye campos Cognito mencionados arriba.

## Relaciones compañía/usuario

- `POST /companies/{companyId}/users`: agrega un usuario existente a una compañía.
- `GET /companies/{companyId}/users`: lista usuarios ligados a la compañía.
- `GET /users/{userId}/companies`: lista compañías asociadas al usuario.

## Autenticación (API)

- `POST /auth/login`: recibe `{ "username": "", "password": "" }`, ejecuta `AdminInitiateAuth` en Cognito y devuelve los tokens (`AccessToken`, `IdToken`, `RefreshToken`, `ExpiresIn`, `TokenType`).
- `POST /auth/logout`: recibe `{ "access_token": "<token>" }` o `{ "username": "<user>" }` y ejecuta `GlobalSignOut`/`AdminUserGlobalSignOut` para invalidar la sesión.

Ambos endpoints están abiertos (sin authorizer) y utilizan las credenciales del backend para interactuar directamente con Cognito.
