from __future__ import annotations

from __future__ import annotations

from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

from ..exceptions import BadRequestError
from ..models.auth import LoginRequest, LogoutRequest
from ..services.auth_service import AuthService
from ..utils.responses import success_response


def register_auth_routes(
    app: APIGatewayRestResolver, auth_service: AuthService
) -> None:
    @app.post("/auth/login")
    def login():
        payload = LoginRequest(**app.current_event.json_body)
        tokens = auth_service.login(payload.username, payload.password)
        return success_response({"tokens": tokens})

    @app.post("/auth/logout")
    def logout():
        payload = LogoutRequest(**app.current_event.json_body)
        access_token = payload.access_token
        username = payload.username
        if not access_token and not username:
            raise BadRequestError("access_token or username is required")
        auth_service.logout(access_token=access_token, username=username)
        return success_response({"message": "User logged out"})
