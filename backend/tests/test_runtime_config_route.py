from __future__ import annotations

import json
from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

from src.routes.runtime_config import register_runtime_config_route


def _event(path: str, method: str) -> dict:
    return {
        "resource": path,
        "path": path,
        "httpMethod": method,
        "headers": {"content-type": "application/json"},
        "multiValueHeaders": {},
        "queryStringParameters": None,
        "multiValueQueryStringParameters": None,
        "pathParameters": None,
        "stageVariables": None,
        "requestContext": {"resourcePath": path, "httpMethod": method},
        "body": None,
        "isBase64Encoded": False,
    }


def test_app_status_defaults(monkeypatch):
    monkeypatch.setenv("APP_MAINTENANCE", "true")
    monkeypatch.setenv("APP_MAINTENANCE_MESSAGE", "Maint")
    monkeypatch.setenv("APP_MIN_VERSION_IOS", "1.0.0")
    monkeypatch.setenv("APP_MIN_VERSION_ANDROID", "2.0.0")
    monkeypatch.setenv("APP_MIN_VERSION_WEB", "3.0.0")

    app = APIGatewayRestResolver()
    register_runtime_config_route(app, repo=None)

    response = app.resolve(_event("/app/status", "GET"), None)
    body = json.loads(response["body"])
    assert body["status"] == "ok"
    data = body["data"]["status"]
    assert data["maintenance"] is True
    assert data["maintenance_message"] == "Maint"
    assert data["force_update"]["ios"] == "1.0.0"
    assert body["data"]["ttl_seconds"] == 30


def test_app_status_from_repo(monkeypatch):
    monkeypatch.delenv("APP_MAINTENANCE", raising=False)
    config = {
        "maintenance": False,
        "maintenance_message": "Scheduled",
        "force_update": {"ios": "9.9.9", "android": None, "web": "2025.1"},
    }

    class FakeRepo:
        def get(self, key: str):
            if key == "app_status":
                return {"config": config, "ttl": 45}
            return None

    app = APIGatewayRestResolver()
    register_runtime_config_route(app, repo=FakeRepo())

    response = app.resolve(_event("/app/status", "GET"), None)
    body = json.loads(response["body"])
    assert body["status"] == "ok"
    data = body["data"]["status"]
    assert data["maintenance"] is False
    assert data["maintenance_message"] == "Scheduled"
    assert data["force_update"]["ios"] == "9.9.9"
    assert data["force_update"]["web"] == "2025.1"
    assert body["data"]["ttl_seconds"] == 45
