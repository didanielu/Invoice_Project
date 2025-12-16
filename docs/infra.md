# Infraestructura CDK

## Contexto y parámetros

- `env`: define el sufijo de tablas DynamoDB y recursos (`qa` por defecto).
- `profile`: se pasa al comando `cdk deploy --profile <name>` para usar las credenciales locales.

## Componentes desplegados

| Recurso | Descripción |
|---------|-------------|
| DynamoDB `Company-<env>` | Billing `PAY_PER_REQUEST`, PK `CompanyId`. |
| DynamoDB `User-<env>` | Billing `PAY_PER_REQUEST`, PK `UserId`. |
| DynamoDB `CompanyUser-<env>` | PK `CompanyId`, SK `UserId`, GSI para consultas por usuario. |
| Cognito User Pool + App Client | Sign-up administrado vía API. | 
| Lambda Functions | Cuatro funciones (`CompanyApi-{env}`, `UserApi-{env}`, `AuthApi-{env}`, `HealthApi-{env}`) definidas desde `backend/src/`, runtime Python 3.11, tracing activo y Powertools (logger/metrics/tracer). |
| API Gateway REST | Integra la Lambda, registra access logs en CloudWatch y habilita métricas/logging a nivel de Stage (authorizer Cognito global salvo `POST /users`). |

## Deploy flow

1. Actualiza dependencias: `pip install -r cdk/requirements.txt`.
2. Sintetiza: `cdk synth -c env=qa`.
3. Despliega: `cdk deploy -c env=qa --profile <profile>`.

> Nota: tablas, lambdas, user pool y stage de API Gateway siguen la convención `{recurso}-{env}` para aislar ambientes automáticamente.

## Extensiones futuras

- Agregar entornos adicionales pasando `-c env=dev|prod`.
- Incorporar Steps Functions u otras colas desde este mismo stack.
- Exportar parámetros (Outputs) para integraciones con otros servicios.
