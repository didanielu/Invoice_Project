from __future__ import annotations

from typing import Any, Dict

import boto3
from botocore.exceptions import ClientError

from ..exceptions import BadRequestError, ServiceError
from ..observability import logger
from ..repositories.auth_attempt_repository import AuthAttemptRepository


class AuthService:
    def __init__(
        self,
        user_pool_id: str,
        client_id: str,
        *,
        client=None,
        attempt_repository: AuthAttemptRepository | None = None,
        max_login_attempts: int = 3,
    ):
        if not user_pool_id or not client_id:
            raise ValueError(
                "COGNITO_USER_POOL_ID and COGNITO_USER_POOL_CLIENT_ID must be configured"
            )
        self.user_pool_id = user_pool_id
        self.client_id = client_id
        self.client = client or boto3.client("cognito-idp")
        self.attempt_repository = attempt_repository
        self.max_login_attempts = max(1, max_login_attempts)

    def login(self, username: str, password: str) -> dict:
        if self._is_account_locked(username):
            raise BadRequestError(
                "Account is locked due to too many failed attempts. Contact support."
            )
        try:
            response = self.client.admin_initiate_auth(
                UserPoolId=self.user_pool_id,
                ClientId=self.client_id,
                AuthFlow="ADMIN_USER_PASSWORD_AUTH",
                AuthParameters={"USERNAME": username, "PASSWORD": password},
            )
            tokens = response.get("AuthenticationResult", {})
            if tokens:
                self._reset_attempts(username)
                self._ensure_email_verified(username, tokens)
            return tokens
        except ClientError as err:
            error_code = err.response["Error"]["Code"]
            if error_code == "UserNotConfirmedException":
                raise BadRequestError(
                    "Email not verified. Please complete the verification link sent to your inbox."
                ) from err
            if error_code == "PasswordResetRequiredException":
                raise BadRequestError(
                    "Password reset is required before logging in."
                ) from err
            if error_code in {"NotAuthorizedException", "UserNotFoundException"}:
                message = self._handle_failed_login(username)
                raise BadRequestError(message) from err
            if error_code == "UserDisabledException":
                raise BadRequestError("Account is disabled.") from err
            raise ServiceError(
                f"Login failed: {err.response['Error']['Message']}"
            ) from err

    def logout(
        self, access_token: str | None = None, username: str | None = None
    ) -> None:
        if access_token:
            try:
                self.client.global_sign_out(AccessToken=access_token)
                return
            except ClientError as err:
                error_code = err.response["Error"]["Code"]
                if error_code == "NotAuthorizedException":
                    raise BadRequestError("Invalid access token") from err
                raise ServiceError(
                    f"Logout failed: {err.response['Error']['Message']}"
                ) from err
        if username:
            try:
                self.client.admin_user_global_sign_out(
                    UserPoolId=self.user_pool_id, Username=username
                )
                return
            except ClientError as err:
                raise ServiceError(
                    f"Logout failed: {err.response['Error']['Message']}"
                ) from err
        raise BadRequestError("access_token or username is required to logout")

    def change_password(
        self, access_token: str, previous_password: str, proposed_password: str
    ) -> None:
        try:
            self.client.change_password(
                AccessToken=access_token,
                PreviousPassword=previous_password,
                ProposedPassword=proposed_password,
            )
        except ClientError as err:
            error_code = err.response["Error"]["Code"]
            if error_code == "NotAuthorizedException":
                raise BadRequestError("Invalid session or password data") from err
            raise ServiceError(
                f"Unable to change password: {err.response['Error']['Message']}"
            ) from err

    def forgot_password(self, username: str) -> None:
        try:
            self.client.forgot_password(ClientId=self.client_id, Username=username)
        except ClientError as err:
            error_code = err.response["Error"]["Code"]
            if error_code in {"InvalidParameterException", "UserNotFoundException"}:
                raise BadRequestError("Unable to start reset process") from err
            raise ServiceError(
                f"Unable to start password recovery: {err.response['Error']['Message']}"
            ) from err

    def confirm_forgot_password(
        self, username: str, confirmation_code: str, new_password: str
    ) -> None:
        try:
            self.client.confirm_forgot_password(
                ClientId=self.client_id,
                Username=username,
                ConfirmationCode=confirmation_code,
                Password=new_password,
            )
            self._reset_attempts(username)
        except ClientError as err:
            error_code = err.response["Error"]["Code"]
            if error_code in {
                "CodeMismatchException",
                "ExpiredCodeException",
                "InvalidPasswordException",
            }:
                raise BadRequestError("Invalid confirmation or password") from err
            raise ServiceError(
                f"Unable to confirm password reset: {err.response['Error']['Message']}"
            ) from err

    def _handle_failed_login(self, username: str) -> str:
        if not self.attempt_repository:
            return "Invalid credentials"
        record = self.attempt_repository.increment(username)
        attempts = int(record.get("attempts", 0))
        logger.warning(
            "Failed login attempt recorded",
            username=username,
            attempts=attempts,
            max_attempts=self.max_login_attempts,
        )
        if attempts >= self.max_login_attempts:
            self._lock_account(username, attempts)
            return "Account locked after too many failed attempts"
        return "Invalid credentials"

    def _reset_attempts(self, username: str) -> None:
        if not self.attempt_repository:
            return
        self.attempt_repository.reset(username)

    def _lock_account(self, username: str, attempts: int) -> None:
        if self.attempt_repository:
            self.attempt_repository.mark_locked(username, attempts)
        try:
            self.client.admin_disable_user(
                UserPoolId=self.user_pool_id, Username=username
            )
        except ClientError as err:
            logger.exception(
                "Failed to disable user after reaching max attempts",
                username=username,
                error=err.response["Error"]["Message"],
            )

    def _is_account_locked(self, username: str) -> bool:
        if not self.attempt_repository:
            return False
        record = self.attempt_repository.get(username)
        return bool(record and record.get("locked"))

    def _ensure_email_verified(self, username: str, tokens: Dict[str, str]) -> None:
        details = self._get_user_details(username)
        attributes = {
            attr["Name"]: attr["Value"] for attr in details.get("UserAttributes", [])
        }
        if attributes.get("email_verified", "false").lower() == "true":
            return
        access_token = tokens.get("AccessToken")
        if access_token:
            try:
                self.client.global_sign_out(AccessToken=access_token)
            except ClientError:
                logger.debug(
                    "Unable to revoke tokens for unverified user", username=username
                )
        raise BadRequestError(
            "Email not verified. Please complete the verification process."
        )

    def _get_user_details(self, username: str) -> Dict[str, Any]:
        response = self.client.admin_get_user(
            UserPoolId=self.user_pool_id, Username=username
        )
        return response
