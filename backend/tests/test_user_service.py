from __future__ import annotations

import boto3
import pytest
from moto import mock_aws

from src.exceptions import NotFoundError
from src.models.common import UserStatus
from src.models.user import UserCreate, UserUpdate
from src.repositories.user_repository import UserRepository
from src.services.user_service import UserService


class FakeCognitoService:
    def __init__(self):
        self.created_users: list[str] = []
        self.last_status: str | None = None
        self.deleted_users: list[str] = []

    def create_user(self, username: str, email: str, name: str, lastname: str) -> dict:
        self.created_users.append(username)
        return {
            "Username": username,
            "UserStatus": "FORCE_CHANGE_PASSWORD",
            "Attributes": [
                {"Name": "sub", "Value": "fake-sub-id"},
                {"Name": "email", "Value": email},
            ],
        }

    def set_status(self, username: str, status):
        self.last_status = status.value
        return "ENABLED"

    def delete_user(self, username: str) -> None:
        self.deleted_users.append(username)


@pytest.fixture
def dynamodb_resource():
    with mock_aws():
        resource = boto3.resource("dynamodb", region_name="us-east-1")
        resource.create_table(
            TableName="User-test",
            KeySchema=[{"AttributeName": "UserId", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "UserId", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        yield resource


def test_create_user_persists_cognito_metadata(dynamodb_resource):
    repo = UserRepository("User-test", dynamodb_resource)
    fake_cognito = FakeCognitoService()
    service = UserService(repo, fake_cognito)
    payload = UserCreate(
        username="jperez",
        name="Juan",
        lastname="Perez",
        email="juan@example.com",
        phone="+52-11-000",
        status="ACTIVE",
    )

    result = service.create_user(payload)

    assert result.user_id.startswith("USER#")
    assert result.cognito_user_id == "fake-sub-id"
    assert result.cognito_status == "ENABLED"


def test_update_user_status_updates_cognito(dynamodb_resource):
    repo = UserRepository("User-test", dynamodb_resource)
    fake_cognito = FakeCognitoService()
    service = UserService(repo, fake_cognito)
    created = service.create_user(
        UserCreate(
            username="jperez",
            name="Juan",
            lastname="Perez",
            email="juan@example.com",
            phone="+52-11-000",
            status="PENDING",
        )
    )

    updated = service.update_user(
        created.user_id, UserUpdate(status=UserStatus.BLOCKED)
    )

    assert updated.status == UserStatus.BLOCKED
    assert updated.cognito_status == "ENABLED"
    assert fake_cognito.last_status == UserStatus.BLOCKED.value


def test_delete_user_marks_deleted_and_calls_cognito(dynamodb_resource):
    repo = UserRepository("User-test", dynamodb_resource)
    fake_cognito = FakeCognitoService()
    service = UserService(repo, fake_cognito)
    created = service.create_user(
        UserCreate(
            username="jperez",
            name="Juan",
            lastname="Perez",
            email="juan@example.com",
            phone="+52-11-000",
            status="ACTIVE",
        )
    )

    service.delete_user(created.user_id)

    stored = repo.get(created.user_id)
    assert stored["status"] == UserStatus.DELETED.value
    assert "jperez" in fake_cognito.deleted_users


def test_list_users_filters_by_status(dynamodb_resource):
    repo = UserRepository("User-test", dynamodb_resource)
    fake_cognito = FakeCognitoService()
    service = UserService(repo, fake_cognito)
    service.create_user(
        UserCreate(
            username="jperez",
            name="Juan",
            lastname="Perez",
            email="juan@example.com",
            phone="+52-11-000",
            status="PENDING",
        )
    )
    service.create_user(
        UserCreate(
            username="mrivera",
            name="Maria",
            lastname="Rivera",
            email="maria@example.com",
            phone="+52-11-001",
            status="ACTIVE",
        )
    )

    result = service.list_users(UserStatus.ACTIVE)

    assert len(result) == 1
    assert result[0].status == UserStatus.ACTIVE


def test_get_user_not_found_raises(dynamodb_resource):
    repo = UserRepository("User-test", dynamodb_resource)
    fake_cognito = FakeCognitoService()
    service = UserService(repo, fake_cognito)

    with pytest.raises(NotFoundError):
        service.get_user("USER#missing")
