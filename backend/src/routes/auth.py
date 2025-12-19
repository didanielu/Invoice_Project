from __future__ import annotations

from __future__ import annotations

from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

from ..exceptions import BadRequestError
from ..models.auth import (
    ChangePasswordRequest,
    ConfirmForgotPasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    LogoutRequest,
)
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

    @app.post("/auth/change-password")
    def change_password():
        payload = ChangePasswordRequest(**app.current_event.json_body)
        auth_service.change_password(
            payload.access_token, payload.previous_password, payload.proposed_password
        )
        return success_response({"message": "Password updated"})

    @app.post("/auth/forgot-password")
    def forgot_password():
        payload = ForgotPasswordRequest(**app.current_event.json_body)
        auth_service.forgot_password(payload.username)
        return success_response(
            {"message": "Password recovery initiated. Check your email."}
        )

    @app.post("/auth/forgot-password/confirm")
    def confirm_forgot_password():
        payload = ConfirmForgotPasswordRequest(**app.current_event.json_body)
        auth_service.confirm_forgot_password(
            payload.username, payload.confirmation_code, payload.new_password
        )
        return success_response({"message": "Password updated"})
