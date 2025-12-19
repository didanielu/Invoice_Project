from __future__ import annotations

import time
from typing import Any, Dict, Optional

from .base import DynamoRepository


class AuthAttemptRepository(DynamoRepository):
    """Tracks failed login attempts per username."""

    def get(self, username: str) -> Optional[Dict[str, Any]]:
        return self.get_item({"Username": username})

    def increment(self, username: str) -> Dict[str, Any]:
        now = int(time.time())
        return self.update_item(
            {"Username": username},
            "SET attempts = if_not_exists(attempts, :zero) + :one, last_attempt_at = :ts",
            {":zero": 0, ":one": 1, ":ts": now},
        )

    def mark_locked(self, username: str, attempts: int) -> Dict[str, Any]:
        now = int(time.time())
        return self.update_item(
            {"Username": username},
            "SET locked = :true, locked_at = :ts, attempts = :attempts",
            {":true": True, ":ts": now, ":attempts": attempts},
        )

    def reset(self, username: str) -> None:
        self.delete_item({"Username": username})
