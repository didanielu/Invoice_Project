from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Optional

from aws_lambda_powertools.event_handler import Response

from .runtime import get_request_id

DEFAULT_HEADERS = {
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Headers": "Content-Type,Authorization,x-idempotency-key",
    "Access-Control-Allow-Methods": "GET,POST,PUT,DELETE,OPTIONS",
}


def _base_payload(
    data: Any, status: str, request_id: Optional[str] = None
) -> dict[str, Any]:
    return {
        "status": status,
        "data": data,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "requestid": request_id or get_request_id(),
    }


def success_response(data: Any = None, status_code: int = 200) -> Response:
    return Response(
        status_code=status_code,
        content_type="application/json",
        headers=DEFAULT_HEADERS,
        body=_base_payload(data=data, status="ok"),
    )


def error_response(
    message: str, status_code: int, details: Any | None = None
) -> Response:
    payload: dict[str, Any] = {"message": message}
    if details is not None:
        payload["details"] = details
    return Response(
        status_code=status_code,
        content_type="application/json",
        headers=DEFAULT_HEADERS,
        body=_base_payload(data=payload, status="error"),
    )
