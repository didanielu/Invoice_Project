from __future__ import annotations

from functools import lru_cache

from aws_lambda_powertools.utilities.typing import LambdaContext

from .app import create_app
from .observability import logger, metrics, tracer
from .utils.idempotency import apply_idempotency
from .utils.runtime import set_request_id


@lru_cache
def _get_app():
    return create_app(
        include_users=True,
        include_feature_flags=True,
        include_runtime_config=True,
        include_idempotency=True,
    )


@apply_idempotency
@logger.inject_lambda_context()
@tracer.capture_lambda_handler
@metrics.log_metrics(capture_cold_start_metric=True)
def lambda_handler(event: dict, context: LambdaContext):
    request_id = event.get("requestContext", {}).get("requestId") or getattr(
        context, "aws_request_id", None
    )
    set_request_id(request_id)
    if request_id:
        logger.append_keys(request_id=request_id)
    app = _get_app()
    return app.resolve(event, context)
