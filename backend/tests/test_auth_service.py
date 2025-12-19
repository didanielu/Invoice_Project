from __future__ import annotations

from typing import Any
from unittest.mock import MagicMock

import pytest
from botocore.exceptions import ClientError

from src.exceptions import BadRequestError
from src.services.auth_service import AuthService


def _client_error(
    code: str, message: str = "boom", operation: str = "Test"
) -> ClientError:
    return ClientError({"Error": {"Code": code, "Message": message}}, operation)


def _service(
    client: Any | None = None,
    repo: Any | None = None,
    max_attempts: int = 3,
) -> AuthService:
    if client is None:
        client = MagicMock()
    client.admin_get_user.return_value = {
        "UserAttributes": [{"Name": "email_verified", "Value": "true"}]
    }
    return AuthService(
        "pool",
        "client",
        client=client,
        attempt_repository=repo,
        max_login_attempts=max_attempts,
    )


def test_login_success_resets_attempts_and_returns_tokens():
    client = MagicMock()
    repo = MagicMock()
    repo.get.return_value = None
    client.admin_initiate_auth.return_value = {
        "AuthenticationResult": {"AccessToken": "abc", "IdToken": "xyz"}
    }
    client.admin_get_user.return_value = {
        "UserAttributes": [{"Name": "email_verified", "Value": "true"}]
    }
    service = _service(client=client, repo=repo)

    result = service.login("jane", "secret")

    assert result["AccessToken"] == "abc"
    repo.reset.assert_called_once_with("jane")
    client.admin_initiate_auth.assert_called_once()


def test_login_failed_increments_and_locks_when_threshold_hit():
    client = MagicMock()
    repo = MagicMock()
    repo.get.return_value = None
    repo.increment.return_value = {"attempts": 3}
    service = _service(client=client, repo=repo, max_attempts=3)
    client.admin_initiate_auth.side_effect = _client_error("NotAuthorizedException")

    with pytest.raises(BadRequestError) as exc:
        service.login("john", "wrong")

    assert "locked" in str(exc.value)
    repo.increment.assert_called_once_with("john")
    repo.mark_locked.assert_called_once_with("john", 3)
    client.admin_disable_user.assert_called_once()


def test_login_blocked_user_short_circuits():
    client = MagicMock()
    repo = MagicMock()
    repo.get.return_value = {"locked": True}
    service = _service(client=client, repo=repo)

    with pytest.raises(BadRequestError):
        service.login("john", "secret")

    client.admin_initiate_auth.assert_not_called()
    repo.increment.assert_not_called()


def test_login_requires_email_verification():
    client = MagicMock()
    repo = MagicMock()
    repo.get.return_value = None
    tokens = {"AccessToken": "abc"}
    client.admin_initiate_auth.return_value = {"AuthenticationResult": tokens}
    service = _service(client=client, repo=repo)
    client.admin_get_user.return_value = {
        "UserAttributes": [{"Name": "email_verified", "Value": "false"}]
    }

    with pytest.raises(BadRequestError) as exc:
        service.login("ana", "secret")

    assert "Email not verified" in str(exc.value)
    client.global_sign_out.assert_called_once_with(AccessToken="abc")


def test_change_password_delegates_to_cognito():
    client = MagicMock()
    service = _service(client=client, repo=None)

    service.change_password("token", "old", "newpass123")

    client.change_password.assert_called_once_with(
        AccessToken="token", PreviousPassword="old", ProposedPassword="newpass123"
    )


def test_forgot_password_flow_calls_cognito_and_resets_attempts():
    client = MagicMock()
    repo = MagicMock()
    service = _service(client=client, repo=repo)

    service.forgot_password("mario")
    client.forgot_password.assert_called_once_with(ClientId="client", Username="mario")

    client.confirm_forgot_password.return_value = {}
    service.confirm_forgot_password("mario", "123456", "StrongPass!1")
    client.confirm_forgot_password.assert_called_once_with(
        ClientId="client",
        Username="mario",
        ConfirmationCode="123456",
        Password="StrongPass!1",
    )
    repo.reset.assert_called_once_with("mario")
