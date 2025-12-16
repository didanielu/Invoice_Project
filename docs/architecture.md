# Arquitectura de Solución

## Visión general

```
Client -> API Gateway (REST, Cognito auth)
           -> AWS Lambda (Python + AWS Lambda Powertools)
                -> DynamoDB Tables (Company, User, CompanyUser)
                -> Amazon Cognito (creación/gestión de usuarios)
```

- **API Gateway** expone los endpoints CRUD. Todos los métodos están protegidos con un authorizer de Cognito excepto la creación de usuarios (`POST /users`), requerida para bootstrap.
- **AWS Lambda** contiene la lógica de negocio, validaciones con Pydantic, trazabilidad/logs con Lambda Powertools (logger, tracer y metrics) y acceso desacoplado a DynamoDB mediante repositorios. Actualmente se despliegan **cuatro funciones**: Compañías, Usuarios, Autenticación y Health. Cada una monta las rutas correspondientes pero comparten la misma base de código y dependencias.
- **DynamoDB** se usa bajo la convención `{tableName}-{env}` para ambientes. `Company` y `User` son tablas independientes; la tabla `CompanyUser` mantiene la relación N:M con un índice secundario que habilita listar compañías por usuario.
- **Cognito User Pool** mantiene el directorio de identidades. Cuando se crea un usuario a través del API se dispara una operación `AdminCreateUser` contra el pool y se persisten los datos en DynamoDB.

## Entidades y claves

| Tabla             | PK          | SK        | Notas                                                                 |
|-------------------|-------------|-----------|-----------------------------------------------------------------------|
| `Company-<env>`   | `CompanyId` | —         | Valores `COMPANY#<uuid>`; atributos: nombre, fullname, email, phone, logo, status, address. |
| `User-<env>`      | `UserId`    | —         | Valores `USER#<uuid>`; atributos: username, name, lastname, email, phone, status. |
| `CompanyUser-<env>` | `CompanyId` | `UserId` | Mantiene relaciones. GSI1 (`UserId` como PK, `CompanyId` como SK) para listar compañías por usuario. |

## Estados permitidos

- **Company**: `ACTIVE`, `INACTIVE`, `DELETED`, `BLOCKED`
- **User**: `ACTIVE`, `BLOCKED`, `PENDING`, `DELETED`

## Consideraciones de escalabilidad

- Repositorios Dynamo utilizan claves particionadas para aprovechar el throughput y simplificar la evolución a otros tipos de almacenamiento.
- Cada capa (modelos, servicios, repositorios) está aislada para permitir reemplazar DynamoDB u orígenes sin reescribir controladores.
- Lambda Powertools aporta trazas, métricas y manejo de cold start (`@logger.inject_lambda_context`, `@tracer.capture_lambda_handler`, `@metrics.log_metrics`), además de logging estructurado en los servicios.
- Las respuestas HTTP pasan por un envoltorio consistente (`ok`, `data`, `timestamp`, `requestid`) y un handler centralizado de errores/validaciones.
- CDK parametriza el ambiente (`-c env=<valor>`) para reutilizar el stack en distintos entornos sin cambios de código.
