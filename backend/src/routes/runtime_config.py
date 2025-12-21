from __future__ import annotations

import os
from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

from ..observability import logger
from ..repositories.runtime_config_repository import RuntimeConfigRepository
from ..utils.responses import success_response


DEFAULT_CACHE_SECONDS = 30


def register_runtime_config_route(
    app: APIGatewayRestResolver, repo: RuntimeConfigRepository | None
) -> None:
    @app.get("/app/status")
    def get_app_status():
        # Defaults from env to avoid hard failure if repo missing
        defaults = {
            "maintenance": os.getenv("APP_MAINTENANCE", "false").lower() == "true",
            "maintenance_message": os.getenv("APP_MAINTENANCE_MESSAGE", ""),
            "force_update": {
                "ios": os.getenv("APP_MIN_VERSION_IOS"),
                "android": os.getenv("APP_MIN_VERSION_ANDROID"),
                "web": os.getenv("APP_MIN_VERSION_WEB"),
            },
        }
        data = defaults
        ttl = DEFAULT_CACHE_SECONDS
        if repo:
            item = repo.get("app_status") or {}
            config = item.get("config") or {}
            ttl = item.get("ttl", DEFAULT_CACHE_SECONDS)
            if isinstance(ttl, str):
                try:
                    ttl = int(ttl)
                except ValueError:
                    ttl = DEFAULT_CACHE_SECONDS
            data = {
                "maintenance": config.get("maintenance", defaults["maintenance"]),
                "maintenance_message": config.get(
                    "maintenance_message", defaults["maintenance_message"]
                ),
                "force_update": {
                    "ios": config.get("force_update", {}).get("ios")
                    or defaults["force_update"]["ios"],
                    "android": config.get("force_update", {}).get("android")
                    or defaults["force_update"]["android"],
                    "web": config.get("force_update", {}).get("web")
                    or defaults["force_update"]["web"],
                },
            }
            logger.debug("Runtime config fetched", ttl=ttl, keys=list(config.keys()))
        return success_response({"status": data, "ttl_seconds": ttl})
