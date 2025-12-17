from __future__ import annotations

import hashlib
import hmac
import json
from typing import Callable, Optional

from aws_lambda_powertools.utilities.idempotency import (
    DynamoDBPersistenceLayer,
    IdempotencyConfig,
    idempotent,
)

try:
    from aws_lambda_powertools.utilities.idempotency import (
        IdempotencyAlreadyInProgressError,
        IdempotencyValidationError,
    )
except Exception:
    from aws_lambda_powertools.utilities.idempotency.exceptions import (
        IdempotencyAlreadyInProgressError,
        IdempotencyValidationError,
    )

from ..config import get_settings
from ..exceptions import BadRequestError  # , ConflictError, ServiceError
from ..observability import logger
from ..utils.responses import error_response
from ..utils.runtime import set_request_id  # , get_request_id

HEADER_NAME = "x-idempotency-key"
SETTINGS = get_settings()
HMAC_SECRET = SETTINGS.idempotency_hmac_secret

if SETTINGS.idempotency_table_name:
    IDEMPOTENCY_PERSISTENCE = DynamoDBPersistenceLayer(
        table_name=SETTINGS.idempotency_table_name,
        expiry_attr="expiration",
    )
    IDEMPOTENCY_CONFIG = IdempotencyConfig(
        event_key_jmespath=f'headers."{HEADER_NAME}"',
        payload_validation_jmespath="{resource: resource, method: httpMethod, path: path, body: body}",
        raise_on_no_idempotency_key=False,
        use_local_cache=True,
    )
else:
    IDEMPOTENCY_PERSISTENCE = None
    IDEMPOTENCY_CONFIG = None


def apply_idempotency(handler: Callable):
    if not IDEMPOTENCY_PERSISTENCE:
        return handler

    decorated = idempotent(
        config=IDEMPOTENCY_CONFIG,
        persistence_store=IDEMPOTENCY_PERSISTENCE,
    )(handler)

    def wrapper(event, context):
        _ensure_request_id(event, context)
        try:
            return decorated(event, context)
        except IdempotencyValidationError as exc:
            logger.warning(
                "Idempotency key reused with different payload", error=str(exc)
            )
            return _to_lambda_response(
                error_response(
                    "x-idempotency-key does not match request payload", status_code=400
                )
            )
        except IdempotencyAlreadyInProgressError as exc:
            logger.info("Idempotent request already in progress", error=str(exc))
            return _to_lambda_response(
                error_response(
                    "Request with this x-idempotency-key is already being processed",
                    status_code=409,
                )
            )
        except Exception as exc:
            logger.exception("Unexpected idempotency error", error=str(exc))
            return _to_lambda_response(
                error_response("Idempotency failure", status_code=500)
            )

    return wrapper


def require_idempotency_key(app) -> str:
    logger.debug(
        "Validating idempotency header",
        path=getattr(app.current_event, "path", ""),
        method=getattr(app.current_event, "http_method", ""),
        has_secret=bool(HMAC_SECRET),
    )
    headers = app.current_event.headers or {}
    header_value: Optional[str] = None
    for key, value in headers.items():
        if key and key.lower() == HEADER_NAME:
            header_value = value
            break
    if not header_value:
        logger.warning(
            "Idempotency header missing",
            path=getattr(app.current_event, "path", ""),
            method=getattr(app.current_event, "http_method", ""),
        )
        raise BadRequestError("x-idempotency-key header is required for this operation")
    if HMAC_SECRET:
        raw_body = getattr(app.current_event, "raw_body", None)
        if raw_body is None:
            raw_body = getattr(app.current_event, "_original_event", {}).get("body")
        raw_body = _normalize_body(raw_body)
        logger.debug(
            "Idempotency body normalized",
            body_length=len(raw_body),
            body_preview=raw_body[:128],
        )
        _validate_hmac_signature(header_value, raw_body)
    _inject_idempotency_header(app, header_value)
    return header_value


def _validate_hmac_signature(header_value: str, raw_body: str) -> None:
    parts = header_value.split("-", 2)
    if len(parts) < 3:
        logger.warning("Invalid idempotency key format", key=header_value)
        raise BadRequestError("Invalid x-idempotency-key format")
    prefix, provided_signature, _ = parts
    if prefix != "REQ":
        logger.warning("Invalid idempotency key prefix", key=header_value)
        raise BadRequestError("Invalid x-idempotency-key format")
    expected_signature = _hmac_signature(raw_body or "")
    if provided_signature.lower() != expected_signature.lower():
        logger.warning(
            "Idempotency signature mismatch",
            provided=provided_signature,
            expected=expected_signature,
        )
        raise BadRequestError("Invalid x-idempotency-key signature")


def _hmac_signature(payload: str) -> str:
    digest = hmac.new(
        HMAC_SECRET.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return digest[:24]


def _normalize_body(raw_body) -> str:
    if raw_body is None:
        return ""
    if isinstance(raw_body, (bytes, bytearray)):
        return raw_body.decode("utf-8")
    if isinstance(raw_body, str):
        return raw_body
    import json

    return json.dumps(raw_body, separators=(",", ":"), sort_keys=True)


def _ensure_request_id(event: dict, context) -> None:
    request_id = event.get("requestContext", {}).get("requestId") or getattr(
        context, "aws_request_id", None
    )
    set_request_id(request_id)
    if request_id:
        logger.append_keys(request_id=request_id)


def _inject_idempotency_header(app, header_value: str) -> None:
    """Normalize header casing so Powertools can extract it via JMESPath."""
    try:
        headers = app.current_event.headers or {}
        headers[HEADER_NAME] = header_value
        app.current_event.headers = headers
    except Exception:
        pass
    original_event = getattr(app.current_event, "_original_event", {})
    if isinstance(original_event, dict):
        headers = original_event.setdefault("headers", {})
        headers[HEADER_NAME] = header_value
    # Also update resolver event if available
    resolver_event = getattr(app, "_event", None)
    if isinstance(resolver_event, dict):
        headers = resolver_event.setdefault("headers", {})
        headers[HEADER_NAME] = header_value


def _to_lambda_response(response) -> dict:
    body = response.body
    if not isinstance(body, (str, bytes)):
        body = json.dumps(body)
    return {
        "statusCode": response.status_code,
        "headers": response.headers,
        "body": body,
        "isBase64Encoded": response.base64_encoded,
    }
