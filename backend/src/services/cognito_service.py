from __future__ import annotations

import boto3

from ..models.common import UserStatus


class CognitoService:
    def __init__(self, user_pool_id: str, client=None):
        if not user_pool_id:
            raise ValueError("COGNITO_USER_POOL_ID is required")
        self.user_pool_id = user_pool_id
        self.client = client or boto3.client("cognito-idp")

    def create_user(self, username: str, email: str, name: str, lastname: str) -> dict:
        response = self.client.admin_create_user(
            UserPoolId=self.user_pool_id,
            Username=username,
            UserAttributes=[
                {"Name": "email", "Value": email},
                {"Name": "name", "Value": name},
                {"Name": "family_name", "Value": lastname},
            ],
            DesiredDeliveryMediums=["EMAIL"],
        )
        self.client.admin_update_user_attributes(
            UserPoolId=self.user_pool_id,
            Username=username,
            UserAttributes=[{"Name": "email_verified", "Value": "false"}],
        )
        return response.get("User", {})

    def set_status(self, username: str, status: UserStatus) -> str:
        if status in (UserStatus.BLOCKED, UserStatus.DELETED, UserStatus.PENDING):
            self.client.admin_disable_user(
                UserPoolId=self.user_pool_id, Username=username
            )
            return "DISABLED"
        elif status == UserStatus.ACTIVE:
            self.client.admin_enable_user(
                UserPoolId=self.user_pool_id, Username=username
            )
            return "ENABLED"
        return "UNKNOWN"

    def delete_user(self, username: str) -> None:
        self.client.admin_delete_user(UserPoolId=self.user_pool_id, Username=username)
