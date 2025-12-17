from __future__ import annotations

from aws_lambda_powertools.event_handler import Response
from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

from ..api_spec import load_spec


def register_docs_route(app: APIGatewayRestResolver) -> None:
    @app.get("/docs/openapi.json")
    def get_openapi_spec():
        return Response(
            status_code=200,
            content_type="application/json",
            body=load_spec(),
        )
