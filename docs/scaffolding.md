# Scaffolding de nuevas entidades

Para acelerar la creación de nuevos CRUDs se añadió un generador que crea la estructura mínima (modelos, repositorios, servicios, rutas, Lambda y prueba base). El objetivo es evitar copiar/pegar y mantener el mismo estilo que `Company` y `User`.

## Uso del generador

```bash
python scripts/scaffold_entity.py Invoice --plural invoices --prefix INVOICE
```

- `name`: Nombre singular de la entidad (acepta `PascalCase`, `snake_case` o `kebab-case`).
- `--plural`: nombre plural que se usará en los paths (`/invoices`). Si se omite, se agrega una `s`.
- `--prefix`: prefijo para el ID (`INVOICE#uuid`). Si se omite se usa `NAME` en mayúsculas.

La herramienta crea los siguientes archivos listos para editar:

```
backend/src/models/invoice.py
backend/src/repositories/invoice_repository.py
backend/src/services/invoice_service.py
backend/src/routes/invoices.py
backend/src/invoice_lambda.py
backend/tests/test_invoice_service.py (placeholder con pytest.skip)
```

Todos los archivos incluyen comentarios `TODO` para resaltar dónde debes añadir campos o lógica adicional.

## Pasos para cablear la entidad

El generador no modifica archivos existentes para mantener el control de los cambios. Después de generar la entidad:

1. **Modelos y validaciones**: Ajusta `models/<entity>.py` con los campos reales (enums, `Field` constraints, etc.).
2. **Repositorio/Servicio**: Personaliza los métodos creados. Por ejemplo, si la tabla usa índices secundarios agrega los helpers necesarios.
3. **`app.py`**:
   - Agrega la nueva dependencia en `_build_dependencies` (repositorio, servicio, etc.).
   - Expone una bandera o registro en `create_app` para registrar las rutas (`register_<plural>_routes`).
4. **Lambda entrypoint**:
   - Actualiza `create_app(include_<entity>=True)` en el archivo generado y crea la definición de la bandera dentro de `create_app`.
   - Registra el nuevo handler en `backend/src/__init__.py` si lo necesitas para empaquetado.
5. **Configuración**:
   - Añade el nombre de la tabla a `backend/src/config.py` y propaga las variables de entorno desde CDK.
   - Si el ID usa un prefijo nuevo, considera agregar un helper dedicado en `utils/identifiers.py`.
6. **Infraestructura CDK**:
   - Usa `_create_table` y `_create_lambda` para crear la nueva tabla y función (`{Resource}-{env}`).
   - Añade la integración al API Gateway y configura el tipo de autenticación (Cognito o público).
7. **Documentación/API**: Actualiza `docs/api.md` y cualquier diagrama relevante con los endpoints y payloads nuevos.
8. **Pruebas**: Reemplaza el placeholder `pytest.skip` con pruebas reales siguiendo el patrón de `test_company_service.py`.

> **Tip:** si necesitas crear varias entidades, versiona los cambios del generador en una rama aparte. Cada ejecución sólo crea archivos nuevos y aborta si alguno ya existe, evitando sobrescrituras accidentales.
