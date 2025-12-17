from __future__ import annotations

import boto3
from botocore.exceptions import ClientError

from ..exceptions import BadRequestError, ServiceError


class AuthService:
    def __init__(self, user_pool_id: str, client_id: str, client=None):
        if not user_pool_id or not client_id:
            raise ValueError(
                "COGNITO_USER_POOL_ID and COGNITO_USER_POOL_CLIENT_ID must be configured"
            )
        self.user_pool_id = user_pool_id
        self.client_id = client_id
        self.client = client or boto3.client("cognito-idp")

    def login(self, username: str, password: str) -> dict:
        try:
            response = self.client.admin_initiate_auth(
                UserPoolId=self.user_pool_id,
                ClientId=self.client_id,
                AuthFlow="ADMIN_USER_PASSWORD_AUTH",
                AuthParameters={"USERNAME": username, "PASSWORD": password},
            )
            return response.get("AuthenticationResult", {})
        except ClientError as err:
            error_code = err.response["Error"]["Code"]
            if error_code in {
                "NotAuthorizedException",
                "UserNotFoundException",
                "UserNotConfirmedException",
            }:
                raise BadRequestError("Invalid credentials") from err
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
