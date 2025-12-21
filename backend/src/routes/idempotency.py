from __future__ import annotations

from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

from ..utils.idempotency import generate_idempotency_key
from ..utils.responses import success_response


def register_idempotency_route(app: APIGatewayRestResolver) -> None:
    @app.post("/idempotency-key")
    def create_idempotency_key():
        body = app.current_event.json_body
        raw_event = getattr(app.current_event, "_original_event", {}) or {}
        key, normalized = generate_idempotency_key(body, raw_event)
        return success_response({"idempotency_key": key, "normalized_body": normalized})
