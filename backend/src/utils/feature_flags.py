from __future__ import annotations

import json
from decimal import Decimal
import time
from typing import Any, Dict, Iterable

import boto3
from aws_lambda_powertools.utilities.feature_flags import FeatureFlags
from aws_lambda_powertools.utilities.feature_flags.base import StoreProvider

from ..config import get_settings
from ..exceptions import ForbiddenError
from ..observability import logger

SETTINGS = get_settings()
FEATURE_FLAGS_HEADER = "x-feature-context"


class DynamoDBStore(StoreProvider):
    """Simple DynamoDB-backed store compatible with Powertools FeatureFlags."""

    def __init__(
        self,
        table_name: str,
        *,
        key_attr: str = "flag",
        value_attr: str = "config",
        boto3_resource: Any | None = None,
        cache_seconds: int = 10,
    ) -> None:
        self.table_name = table_name
        self.key_attr = key_attr
        self.value_attr = value_attr
        self._dynamodb = boto3_resource or boto3.resource("dynamodb")
        self._table = self._dynamodb.Table(table_name)
        self._cache_seconds = cache_seconds
        self._cache_expires_at: float = 0
        self._cache: dict[str, Any] | None = None

    @property
    def get_raw_configuration(self) -> dict[str, Any]:
        now = time.time()
        if self._cache and now < self._cache_expires_at:
            return self._cache

        items = list(self._scan_items())
        config: dict[str, Any] = {}
        for item in items:
            key = item.get(self.key_attr)
            if not key:
                continue
            config[key] = _coerce_decimal(item.get(self.value_attr, {}))

        self._cache = config
        self._cache_expires_at = now + self._cache_seconds
        return config

    def get_configuration(self) -> dict[str, Any]:
        return self.get_raw_configuration

    def _scan_items(self) -> Iterable[dict[str, Any]]:
        response = self._table.scan()
        yield from response.get("Items", [])
        while response.get("LastEvaluatedKey"):
            response = self._table.scan(ExclusiveStartKey=response["LastEvaluatedKey"])
            yield from response.get("Items", [])


def _coerce_decimal(value: Any) -> Any:
    if isinstance(value, list):
        return [_coerce_decimal(v) for v in value]
    if isinstance(value, dict):
        return {k: _coerce_decimal(v) for k, v in value.items()}
    if isinstance(value, Decimal):
        if value % 1 == 0:
            return int(value)
        return float(value)
    return value


if SETTINGS.feature_flags_table_name:
    _store = DynamoDBStore(
        table_name=SETTINGS.feature_flags_table_name,
        key_attr="flag",
        value_attr="config",
    )
    feature_flags = FeatureFlags(store=_store)
else:
    feature_flags = None


def evaluate_flag(
    flag_name: str,
    *,
    event: Dict[str, Any] | None = None,
    default: bool = False,
    extra_context: Dict[str, Any] | None = None,
) -> bool:
    if not feature_flags:
        return default
    context = _build_context(event or {}, extra_context or {})
    return feature_flags.evaluate(
        name=flag_name, default_value=default, context=context
    )


def get_flags_for_event(
    event: Dict[str, Any] | None = None, names: list[str] | None = None
) -> Dict[str, Any]:
    """Evaluate multiple flags (or all enabled) for the given event context."""
    if not feature_flags:
        return {}
    context = _build_context(event or {}, {})
    if names:
        return {
            name: feature_flags.evaluate(
                name=name, default_value=False, context=context
            )
            for name in names
        }
    return feature_flags.get_enabled_features(context=context)


def get_cache_ttl_seconds() -> int:
    """Expose store cache TTL so clients can mirror it."""
    if _store and hasattr(_store, "_cache_seconds"):
        return getattr(_store, "_cache_seconds")
    return 0


def require_feature_flag(
    app,
    flag_name: str,
    *,
    default: bool = True,
    message: str | None = None,
) -> None:
    resolver_event = getattr(app, "current_event", None)
    if resolver_event is not None:
        raw_event = getattr(resolver_event, "_original_event", None) or getattr(
            resolver_event, "raw_event", None
        )
        event = raw_event or getattr(app, "_event", None) or {}
    else:
        event = getattr(app, "_event", None) or {}
    enabled = evaluate_flag(flag_name, event=event, default=default)
    if not enabled:
        logger.info("Feature flag disabled", flag=flag_name, default=default)
        raise ForbiddenError(message or "Feature not enabled for this tenant")


def _build_context(
    event: Dict[str, Any], extra_context: Dict[str, Any]
) -> Dict[str, Any]:
    context: Dict[str, Any] = {}
    claims = _extract_claims(event)
    headers = _extract_headers(event)

    tenant = claims.get(SETTINGS.feature_flags_tenant_claim) or headers.get(
        SETTINGS.feature_flags_tenant_header.lower()
    )
    plan = claims.get(SETTINGS.feature_flags_plan_claim) or headers.get(
        SETTINGS.feature_flags_plan_header.lower()
    )

    if tenant:
        context["tenant"] = tenant
    if plan:
        context["plan"] = plan

    custom_context = headers.get(FEATURE_FLAGS_HEADER)
    if custom_context:
        try:
            context.update(json.loads(custom_context))
        except json.JSONDecodeError:
            logger.warning(
                "Invalid JSON in feature context header", header=custom_context
            )

    context.update(extra_context)
    return context


def _extract_claims(event: Dict[str, Any]) -> Dict[str, Any]:
    authorizer = event.get("requestContext", {}).get("authorizer", {})
    if "claims" in authorizer:
        return authorizer.get("claims", {}) or {}
    jwt = authorizer.get("jwt", {})
    return jwt.get("claims", {}) or {}


def _extract_headers(event: Dict[str, Any]) -> Dict[str, str]:
    headers = event.get("headers") or {}
    return {str(key).lower(): value for key, value in headers.items()}
