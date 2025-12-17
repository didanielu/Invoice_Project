#!/usr/bin/env python3
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from string import Template
from textwrap import dedent

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_SRC = REPO_ROOT / "backend" / "src"
TESTS_DIR = REPO_ROOT / "backend" / "tests"


def _to_pascal(raw: str) -> str:
    parts = re.split(r"[^\w]", raw)
    return "".join(part.capitalize() for part in parts if part)


def _to_snake(raw: str) -> str:
    name = re.sub("(.)([A-Z][a-z]+)", r"\1_\2", raw)
    name = re.sub("([a-z0-9])([A-Z])", r"\1_\2", name)
    return name.replace("-", "_").replace(" ", "_").lower()


def _default_plural(base: str) -> str:
    if base.endswith("y") and base[-2:] not in {"ay", "ey", "iy", "oy", "uy"}:
        return base[:-1] + "ies"
    if base.endswith(("s", "sh", "ch", "x", "z")):
        return base + "es"
    return base + "s"


def _to_kebab(raw: str) -> str:
    return raw.replace("_", "-").lower()


MODEL_TEMPLATE = Template(
    dedent(
        """
        from enum import Enum

        from pydantic import BaseModel, Field, field_validator


        class ${Entity}Status(str, Enum):
            ACTIVE = "ACTIVE"
            DISABLED = "DISABLED"


        class ${Entity}Base(BaseModel):
            name: str = Field(..., max_length=128)
            status: ${Entity}Status = ${Entity}Status.ACTIVE
            # TODO: agrega los campos obligatorios para ${Entity}

            @field_validator("name", mode="before")
            @classmethod
            def _strip_strings(cls, value):
                if isinstance(value, str):
                    return value.strip()
                return value


        class ${Entity}Create(${Entity}Base):
            pass


        class ${Entity}Update(BaseModel):
            name: str | None = Field(default=None, max_length=128)
            status: ${Entity}Status | None = None
            # TODO: agrega los campos actualizables para ${Entity}


        class ${Entity}Model(${Entity}Base):
            ${entity}_id: str = Field(..., alias="${EntityId}")

            class Config:
                populate_by_name = True


        class ${Entity}Response(${Entity}Model):
            pass
        """
    ).strip()
)

REPOSITORY_TEMPLATE = Template(
    dedent(
        """
        from typing import Any, Dict, List, Optional

        from boto3.dynamodb.conditions import Attr

        from .base import DynamoRepository


        class ${Entity}Repository(DynamoRepository):
            def create(self, item: Dict[str, Any]) -> None:
                self.put_item(item, condition_expression="attribute_not_exists(${EntityId})")

            def get(self, ${entity}_id: str) -> Optional[Dict[str, Any]]:
                return self.get_item({"${EntityId}": ${entity}_id})

            def delete(self, ${entity}_id: str) -> None:
                self.delete_item({"${EntityId}": ${entity}_id})

            def update(self, ${entity}_id: str, attrs: Dict[str, Any]) -> Dict[str, Any]:
                expressions = []
                names: Dict[str, str] = {}
                values: Dict[str, Any] = {}
                for idx, (key, value) in enumerate(attrs.items(), start=1):
                    placeholder = f":val{idx}"
                    name_placeholder = f"#attr{idx}"
                    expressions.append(f"{name_placeholder} = {placeholder}")
                    names[name_placeholder] = key
                    values[placeholder] = value
                update_expression = "SET " + ", ".join(expressions)
                return self.update_item(
                    {"${EntityId}": ${entity}_id},
                    update_expression,
                    values,
                    names,
                )

            def list(self, status: Optional[str] = None) -> List[Dict[str, Any]]:
                if status:
                    return self.scan(Attr("status").eq(status))
                return self.scan()
        """
    ).strip()
)

SERVICE_TEMPLATE = Template(
    dedent(
        """
        from __future__ import annotations

        from typing import List

        from aws_lambda_powertools.metrics import MetricUnit
        from botocore.exceptions import ClientError

        from ..exceptions import ConflictError, NotFoundError
        from ..models.${entity} import ${Entity}Create, ${Entity}Response, ${Entity}Update
        from ..observability import logger, metrics, tracer
        from ..repositories.${entity}_repository import ${Entity}Repository
        from ..utils.identifiers import prefixed_id


        class ${Entity}Service:
            def __init__(self, repository: ${Entity}Repository):
                self.repository = repository

            @tracer.capture_method
            def create_${entity}(self, payload: ${Entity}Create) -> ${Entity}Response:
                ${entity}_id = prefixed_id("${prefix}")
                item = {"${EntityId}": ${entity}_id, **payload.model_dump()}
                try:
                    self.repository.create(item)
                except ClientError as err:
                    if err.response["Error"]["Code"] == "ConditionalCheckFailedException":
                        raise ConflictError(f"${Entity} {{${entity}_id}} already exists") from err
                    raise
                metrics.add_metric("${Entity}Created", MetricUnit.Count, 1)
                logger.info("${Entity} created", ${entity}_id=${entity}_id)
                return ${Entity}Response(**item)

            @tracer.capture_method
            def get_${entity}(self, ${entity}_id: str) -> ${Entity}Response:
                item = self.repository.get(${entity}_id)
                if not item:
                    raise NotFoundError(f"${Entity} {{${entity}_id}} not found")
                return ${Entity}Response(**item)

            @tracer.capture_method
            def update_${entity}(self, ${entity}_id: str, payload: ${Entity}Update) -> ${Entity}Response:
                current = self.repository.get(${entity}_id)
                if not current:
                    raise NotFoundError(f"${Entity} {{${entity}_id}} not found")
                updates = payload.model_dump(exclude_none=True)
                if not updates:
                    return ${Entity}Response(**current)
                updated = self.repository.update(${entity}_id, updates)
                logger.info("${Entity} updated", ${entity}_id=${entity}_id, changes=list(updates.keys()))
                return ${Entity}Response(**updated)

            @tracer.capture_method
            def delete_${entity}(self, ${entity}_id: str) -> None:
                current = self.repository.get(${entity}_id)
                if not current:
                    raise NotFoundError(f"${Entity} {{${entity}_id}} not found")
                self.repository.delete(${entity}_id)
                metrics.add_metric("${Entity}Deleted", MetricUnit.Count, 1)
                logger.info("${Entity} deleted", ${entity}_id=${entity}_id)

            @tracer.capture_method
            def list_${entity_plural}(self, status: str | None = None) -> List[${Entity}Response]:
                items = self.repository.list(status)
                return [${Entity}Response(**item) for item in items]
        """
    ).strip()
)

ROUTES_TEMPLATE = Template(
    dedent(
        """
        from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

        from ..models.${entity} import ${Entity}Create, ${Entity}Update
        from ..services.${entity}_service import ${Entity}Service
        from ..utils.responses import success_response


        def register_${entity_plural}_routes(
            app: APIGatewayRestResolver,
            service: ${Entity}Service,
        ) -> None:
            @app.post("${route_path}")
            def create_${entity}():
                payload = ${Entity}Create(**app.current_event.json_body)
                result = service.create_${entity}(payload)
                return success_response(result.model_dump(by_alias=True), status_code=201)

            @app.get("${route_path}/<${entity}_id>")
            def get_${entity}(${entity}_id: str):
                result = service.get_${entity}(${entity}_id)
                return success_response(result.model_dump(by_alias=True))

            @app.put("${route_path}/<${entity}_id>")
            def update_${entity}(${entity}_id: str):
                payload = ${Entity}Update(**app.current_event.json_body)
                result = service.update_${entity}(${entity}_id, payload)
                return success_response(result.model_dump(by_alias=True))

            @app.delete("${route_path}/<${entity}_id>")
            def delete_${entity}(${entity}_id: str):
                service.delete_${entity}(${entity}_id)
                return success_response({"message": "${Entity} deleted"})

            @app.get("${route_path}")
            def list_${entity_plural}():
                status = app.current_event.get_query_string_value(name="status", default_value=None)
                items = service.list_${entity_plural}(status)
                return success_response([item.model_dump(by_alias=True) for item in items])
        """
    ).strip()
)

LAMBDA_TEMPLATE = Template(
    dedent(
        """
        from __future__ import annotations

        from functools import lru_cache

        from aws_lambda_powertools.utilities.typing import LambdaContext

        from .app import create_app
        from .observability import logger, metrics, tracer
        from .utils.runtime import set_request_id


        @lru_cache
        def _get_app():
            # TODO: agrega la bandera correspondiente en create_app y reemplaza el include adecuado.
            return create_app(include_${entity_plural}=True)


        @logger.inject_lambda_context()
        @tracer.capture_lambda_handler
        @metrics.log_metrics(capture_cold_start_metric=True)
        def lambda_handler(event: dict, context: LambdaContext):
            request_id = (
                event.get("requestContext", {}).get("requestId")
                or getattr(context, "aws_request_id", None)
            )
            set_request_id(request_id)
            if request_id:
                logger.append_keys(request_id=request_id)
            app = _get_app()
            return app.resolve(event, context)
        """
    ).strip()
)

TEST_TEMPLATE = Template(
    dedent(
        """
        import pytest


        @pytest.mark.skip(reason="Implementa pruebas para ${Entity}Service")
        def test_${entity}_service_placeholder():
            assert True
        """
    ).strip()
)


def write_file(path: Path, content: str) -> None:
    if path.exists():
        raise FileExistsError(f"{path} already exists")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Genera scaffolding para un nuevo CRUD."
    )
    parser.add_argument(
        "name", help="Nombre singular en PascalCase o snake_case (por ejemplo Invoice)"
    )
    parser.add_argument(
        "--plural",
        help="Plural para las rutas (por ejemplo invoices). Por defecto se infiere agregando 's'.",
    )
    parser.add_argument(
        "--prefix",
        help="Prefijo para los IDs (por defecto el nombre en mayúsculas).",
    )
    args = parser.parse_args()

    entity_pascal = _to_pascal(args.name)
    entity_snake = _to_snake(entity_pascal)
    plural_raw = args.plural or _default_plural(entity_snake)
    entity_plural_snake = _to_snake(plural_raw)
    entity_plural_route = "/" + _to_kebab(entity_plural_snake)
    id_attribute = f"{entity_pascal}Id"
    prefix = (args.prefix or entity_pascal).upper()

    context = {
        "Entity": entity_pascal,
        "EntityId": id_attribute,
        "entity": entity_snake,
        "entity_plural": entity_plural_snake,
        "route_path": entity_plural_route,
        "prefix": prefix,
    }

    files = {
        BACKEND_SRC / "models" / f"{entity_snake}.py": MODEL_TEMPLATE,
        BACKEND_SRC
        / "repositories"
        / f"{entity_snake}_repository.py": REPOSITORY_TEMPLATE,
        BACKEND_SRC / "services" / f"{entity_snake}_service.py": SERVICE_TEMPLATE,
        BACKEND_SRC / "routes" / f"{entity_plural_snake}.py": ROUTES_TEMPLATE,
        BACKEND_SRC / f"{entity_snake}_lambda.py": LAMBDA_TEMPLATE,
        TESTS_DIR / f"test_{entity_snake}_service.py": TEST_TEMPLATE,
    }

    created_files: list[Path] = []
    try:
        for path, template in files.items():
            write_file(path, template.substitute(context))
            created_files.append(path.relative_to(REPO_ROOT))
    except FileExistsError as exc:
        for path in created_files:
            (REPO_ROOT / path).unlink(missing_ok=True)
        print(f"[ERROR] {exc}", file=sys.stderr)
        sys.exit(1)

    print("Archivos generados:")
    for path in created_files:
        print(f" - {path}")
    print(
        "\nSigue las instrucciones en docs/scaffolding.md para conectar los servicios, "
        "tablas y rutas en app.py/CDK."
    )


if __name__ == "__main__":
    main()
