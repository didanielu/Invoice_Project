from __future__ import annotations

import time
from typing import List

from aws_lambda_powertools.metrics import MetricUnit
from botocore.exceptions import ClientError

from ..exceptions import ConflictError, NotFoundError, ServiceError
from ..models.common import UserStatus
from ..models.user import UserCreate, UserResponse, UserUpdate
from ..observability import logger, metrics, tracer
from ..repositories.user_repository import UserRepository
from ..services.cognito_service import CognitoService
from ..utils import identifiers


class UserService:
    def __init__(self, repository: UserRepository, cognito: CognitoService):
        self.repository = repository
        self.cognito = cognito

    @tracer.capture_method
    def create_user(self, payload: UserCreate) -> UserResponse:
        user_id = identifiers.user_id()
        try:
            cognito_user = self.cognito.create_user(
                payload.username, payload.email, payload.name, payload.lastname
            )
            cognito_state = self.cognito.set_status(payload.username, payload.status)
        except ClientError as err:
            error_code = err.response["Error"]["Code"]
            if error_code == "UsernameExistsException":
                logger.warning(
                    "Cognito username already exists", username=payload.username
                )
                raise ConflictError("Username or email already exists") from err
            logger.exception("Cognito operation failed", operation=err.operation_name)
            raise ServiceError(
                f"Cognito error: {err.response['Error']['Message']}"
            ) from err
        attributes = {
            attr["Name"]: attr["Value"] for attr in cognito_user.get("Attributes", [])
        }
        item = {
            "UserId": user_id,
            **payload.model_dump(),
            "cognito_user_id": attributes.get("sub"),
            "cognito_status": cognito_state or cognito_user.get("UserStatus"),
            "cognito_synced_at": int(time.time()),
        }
        try:
            self.repository.create(item)
        except ClientError as err:
            if err.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise ConflictError(f"User {user_id} already exists") from err
            raise
        metrics.add_metric("UserCreated", MetricUnit.Count, 1)
        logger.info("User created", user_id=user_id, username=payload.username)
        return UserResponse(**item)

    @tracer.capture_method
    def get_user(self, user_id: str) -> UserResponse:
        item = self.repository.get(user_id)
        if not item:
            raise NotFoundError(f"User {user_id} not found")
        return UserResponse(**item)

    @tracer.capture_method
    def update_user(self, user_id: str, payload: UserUpdate) -> UserResponse:
        existing = self.repository.get(user_id)
        if not existing:
            raise NotFoundError(f"User {user_id} not found")
        updates = payload.model_dump(exclude_none=True)
        if not updates:
            return UserResponse(**existing)
        update_payload = dict(updates)
        if "status" in updates:
            new_state = self.cognito.set_status(
                existing["username"], UserStatus(updates["status"])
            )
            update_payload["cognito_status"] = new_state
            update_payload["cognito_synced_at"] = int(time.time())
        updated = self.repository.update(user_id, update_payload)
        logger.info(
            "User updated", user_id=user_id, changes=list(update_payload.keys())
        )
        return UserResponse(**updated)

    @tracer.capture_method
    def delete_user(self, user_id: str) -> None:
        item = self.repository.get(user_id)
        if not item:
            raise NotFoundError(f"User {user_id} not found")
        self.repository.update(
            user_id,
            {
                "status": UserStatus.DELETED.value,
                "cognito_status": "DELETED",
                "cognito_synced_at": int(time.time()),
            },
        )
        self.cognito.delete_user(item["username"])
        metrics.add_metric("UserDeleted", MetricUnit.Count, 1)
        logger.info("User deleted", user_id=user_id, username=item["username"])

    @tracer.capture_method
    def list_users(self, status: UserStatus | None = None) -> List[UserResponse]:
        items = self.repository.list(status.value if status else None)
        return [UserResponse(**item) for item in items]
