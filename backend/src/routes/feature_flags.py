from __future__ import annotations

from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

from ..observability import logger
from ..utils.feature_flags import get_cache_ttl_seconds, get_flags_for_event
from ..utils.responses import success_response


def register_feature_flags_route(app: APIGatewayRestResolver) -> None:
    @app.get("/feature-flags")
    def get_feature_flags():
        names_param = app.current_event.get_query_string_value(
            name="names", default_value=None
        )
        names = (
            [name.strip() for name in names_param.split(",") if name.strip()]
            if names_param
            else None
        )
        raw_event = getattr(app.current_event, "_original_event", None) or {}
        flags = get_flags_for_event(raw_event, names)
        ttl = get_cache_ttl_seconds()
        logger.debug("Feature flags evaluated", flags=list(flags.keys()), ttl=ttl)
        return success_response({"flags": flags, "ttl_seconds": ttl})
