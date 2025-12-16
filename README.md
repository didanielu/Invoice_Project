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

## Gobernanza y CI

- Ejecuta `python scripts/validate_structure.py` antes de abrir un PR para asegurar que la estructura base (lambdas dedicadas, scaffolding y docs) siga intacta.
- El pipeline de Bitbucket (`bitbucket-pipelines.yml`) está parametrizado por entorno: siempre ejecuta validaciones/tests, luego `cdk synth`, y despliega automáticamente al entorno correspondiente cuando se hace push a `qa` o `prod` (usando `cdk deploy -c env=<env>`). Configura los `deployment environments` en Bitbucket para administrar permisos y variables.
- Configura los hooks locales con `pip install pre-commit && pre-commit install` (usa `.pre-commit-config.yaml`). Ejecutará Ruff, arreglos de formato y `python scripts/validate_structure.py` + `pytest` antes de cada commit.
