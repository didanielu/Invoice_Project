from __future__ import annotations

import json

from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

from src.routes.idempotency import register_idempotency_route


def _event(body: dict | None) -> dict:
    return {
        "resource": "/idempotency-key",
        "path": "/idempotency-key",
        "httpMethod": "POST",
        "headers": {"content-type": "application/json"},
        "multiValueHeaders": {},
        "queryStringParameters": None,
        "multiValueQueryStringParameters": None,
        "pathParameters": None,
        "stageVariables": None,
        "requestContext": {
            "resourcePath": "/idempotency-key",
            "httpMethod": "POST",
            "authorizer": {"claims": {"cognito:username": "user1", "sub": "1234-5678"}},
        },
        "body": json.dumps(body) if body is not None else None,
        "isBase64Encoded": False,
    }


def test_generate_idempotency_key():
    app = APIGatewayRestResolver()
    register_idempotency_route(app)
    payload = {"foo": "bar"}
    response = app.resolve(_event(payload), None)
    body = json.loads(response["body"])
    assert body["status"] == "ok"
    data = body["data"]
    assert "idempotency_key" in data
    assert data["normalized_body"]
