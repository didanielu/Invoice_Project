# InvoiceCodex

Servicio API serverless en Python que expone operaciones CRUD para compañías y usuarios, desplegado en AWS mediante CDK y alineado con buenas prácticas (Lambda Powertools, DynamoDB y Cognito). Este repositorio contiene tanto el código de la función Lambda como la infraestructura necesaria para levantar el entorno de forma reproducible.

- **Backend** (`backend/`): Código Python con AWS Lambda Powertools. Se empaquetan **cuatro Lambdas** (Companies, Users, Auth y Health) que comparten los mismos servicios/repositorios y exponen los endpoints REST sin duplicar lógica.
- **Infraestructura** (`cdk/`): Aplicación AWS CDK (Python) que crea tablas DynamoDB (`Company-<env>`, `User-<env>`, `CompanyUser-<env>`), API Gateway, Lambda y un Cognito User Pool. El ambiente (`env`) se pasa como contexto en CDK (por defecto `qa`).
- **Documentación** (`docs/`): Guías de arquitectura, APIs y onboarding para acelerar el ramp‑up de nuevos miembros.

## Flujo de trabajo sugerido

1. **Preparar dependencias**
   - Backend: `python -m venv .venv && source .venv/bin/activate && pip install -r backend/requirements.txt`
   - Herramientas de desarrollo/test (`pytest`, `moto`): `pip install -r backend/requirements-dev.txt`
   - Infraestructura: `python -m venv .cdk && source .cdk/bin/activate && pip install -r cdk/requirements.txt`
   - _Nota_: el backend usa Pydantic `>=2.7`; reinstala el entorno si antes tenías dependencias distintas para evitar conflictos de importación.
2. **Pruebas locales**: Ejecuta `pytest backend/tests` para validar servicios (usa `moto` para emular AWS) o invoca el handler usando `sam local invoke`/`gamma`.
3. **Synth y despliegue**:
   ```bash
   cd cdk
   cdk synth -c env=qa
   cdk deploy -c env=qa --profile <tu-profile>
   ```
4. **CI**: El workflow `.github/workflows/ci.yml` ejecuta `pytest` y `cdk synth` en cada push/PR para mantener calidad y detectar regresiones temprano.

> Todos los recursos y el stage de API Gateway se nombran con la convención `{recurso}-{env}` (ej. `Company-qa`, `CompanyApi-qa`, API stage `.../qa/...`).

Consulta `docs/` para una descripción detallada de la arquitectura lógica, los contratos de la API y los pasos de onboarding.

## Plantilla para nuevas entidades

Cuando necesites crear otro CRUD (tabla + servicio + Lambda), ejecuta el generador incluido:

```bash
python scripts/scaffold_entity.py Invoice --plural invoices --prefix INVOICE
```

Esto crea los archivos base en `backend/src` y una prueba placeholder. Luego conecta los repositorios/servicios en `app.py`, define la tabla/Lambda en CDK y documenta los endpoints siguiendo la guía `docs/scaffolding.md`.

## Documentación de la API

- Genera o actualiza el contrato OpenAPI con `python scripts/generate_openapi.py`. Este comando crea dos artefactos sincronizados: `backend/src/api_spec/openapi.json` (incluido en las Lambdas para exponer `/docs/openapi.json`) y `docs/openapi.json` (consúmelo desde tu Developer Portal).
- El endpoint público `GET /docs/openapi.json` está disponible en la Lambda de health y devuelve el mismo JSON sin envoltura, por lo que puedes conectarlo directamente a Backstage, Stoplight u otra herramienta.
- Las operaciones que cambian estado (`POST`, `PUT`, `DELETE`) exigen el header `x-idempotency-key` y la Lambda aplica AWS Lambda Powertools Idempotency usando DynamoDB para evitar solicitudes duplicadas.
- El TTL de idempotencia se calcula en el stack: 1 hora en entornos no productivos y 24 horas en `prod/prd`. Si necesitas otro valor puntual, puedes sobrescribirlo con `-c idempotency_ttl_hours=<horas>` al ejecutar `cdk synth/deploy`.
- Para reforzar la integridad del header, define `IDEMPOTENCY_HMAC_SECRET` (idealmente vía SSM/Secrets Manager) y los clientes deben generar la clave como `REQ-<HMAC-SHA256(body, secret)[:24]>-<uuid>` (ver ejemplo en `docs/api.md`).
- **Feature flags**: las Lambdas consultan la tabla DynamoDB `FeatureFlags-<env>` mediante Powertools. Cada request construye un contexto con `tenant` (claim `custom:company_id` o header `x-company-id`), `plan` (`custom:plan_id` o header `x-plan-id`) y un mapa opcional en `X-Feature-Context` (JSON). Usa este mecanismo para habilitar funcionalidades por cliente o plan sin redeploy. Ejemplo: `POST /companies/{companyId}/users` requiere el flag `companies.link_users`.
- Sigue complementando la descripción funcional en `docs/api.md` para detallar casos de uso, ejemplos y requisitos adicionales.

## Gobernanza y CI

- Ejecuta `python scripts/validate_structure.py` antes de abrir un PR para asegurar que la estructura base (lambdas dedicadas, scaffolding y docs) siga intacta.
- El pipeline de Bitbucket (`bitbucket-pipelines.yml`) está parametrizado por entorno: siempre ejecuta validaciones/tests, luego `cdk synth`, y despliega automáticamente al entorno correspondiente cuando se hace push a `qa` o `prod` (usando `cdk deploy -c env=<env>`). Configura los `deployment environments` en Bitbucket para administrar permisos y variables.
- Configura los hooks locales con `pip install pre-commit && pre-commit install` (usa `.pre-commit-config.yaml`). Ejecutará Ruff, arreglos de formato y `python scripts/validate_structure.py` + `pytest` antes de cada commit.
- Si necesitas inyectar el secreto HMAC para idempotencia desde la infraestructura, pasa `-c idempotency_hmac_secret=<valor>` al ejecutar CDK (o referencia un parámetro de SSM y asígnalo a `IDEMPOTENCY_HMAC_SECRET` vía variable de entorno en Lambda).
