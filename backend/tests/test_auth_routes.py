from __future__ import annotations

import json
from unittest.mock import MagicMock

import pytest
from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

from src.routes.auth import register_auth_routes


def _event(path: str, method: str, body: dict | None = None) -> dict:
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
        "body": json.dumps(body) if body is not None else None,
        "isBase64Encoded": False,
    }


@pytest.fixture
def auth_app():
    app = APIGatewayRestResolver()
    service = MagicMock()
    register_auth_routes(app, service)
    return app, service


def test_login_route_invokes_service(auth_app):
    app, service = auth_app
    service.login.return_value = {"AccessToken": "abc"}
    response = app.resolve(
        _event("/auth/login", "POST", {"username": "ana", "password": "secret"}), None
    )
    body = json.loads(response["body"])
    assert body["status"] == "ok"
    assert body["data"]["tokens"]["AccessToken"] == "abc"
    service.login.assert_called_once_with("ana", "secret")


def test_logout_route_accepts_username(auth_app):
    app, service = auth_app
    response = app.resolve(_event("/auth/logout", "POST", {"username": "ana"}), None)
    body = json.loads(response["body"])
    assert body["data"]["message"] == "User logged out"
    service.logout.assert_called_once_with(access_token=None, username="ana")


def test_change_password_route(auth_app):
    app, service = auth_app
    response = app.resolve(
        _event(
            "/auth/change-password",
            "POST",
            {
                "access_token": "token",
                "previous_password": "OldPass!2",
                "proposed_password": "NewPassword!2",
            },
        ),
        None,
    )
    body = json.loads(response["body"])
    assert body["data"]["message"] == "Password updated"
    service.change_password.assert_called_once_with(
        "token", "OldPass!2", "NewPassword!2"
    )


def test_forgot_password_routes(auth_app):
    app, service = auth_app
    app.resolve(
        _event("/auth/forgot-password", "POST", {"username": "ana"}),
        None,
    )
    service.forgot_password.assert_called_once_with("ana")

    app.resolve(
        _event(
            "/auth/forgot-password/confirm",
            "POST",
            {
                "username": "ana",
                "confirmation_code": "123456",
                "new_password": "VeryStrong!1",
            },
        ),
        None,
    )
    service.confirm_forgot_password.assert_called_once_with(
        "ana", "123456", "VeryStrong!1"
    )
