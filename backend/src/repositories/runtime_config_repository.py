from __future__ import annotations

import time
from typing import Any, Dict, Optional

from .base import DynamoRepository


class RuntimeConfigRepository(DynamoRepository):
    """Simple repository to fetch runtime config values from DynamoDB."""

    def __init__(
        self, table_name: str, dynamodb_resource=None, cache_seconds: int = 10
    ):
        super().__init__(table_name, dynamodb_resource)
        self._cache_seconds = cache_seconds
        self._cache_expires_at: float = 0
        self._cache: dict[str, Any] = {}

    def get(self, key: str) -> Optional[Dict[str, Any]]:
        now = time.time()
        if self._cache and now < self._cache_expires_at:
            return self._cache.get(key)
        item = super().get_item({"key": key})
        if item:
            self._cache[key] = item
            self._cache_expires_at = now + self._cache_seconds
        return item
