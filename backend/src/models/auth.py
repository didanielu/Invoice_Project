from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., max_length=128)
    password: str = Field(..., min_length=6, max_length=256)


class LogoutRequest(BaseModel):
    access_token: str | None = Field(default=None, max_length=4096)
    username: str | None = Field(default=None, max_length=128)


class ChangePasswordRequest(BaseModel):
    access_token: str = Field(..., max_length=4096)
    previous_password: str = Field(..., min_length=6, max_length=256)
    proposed_password: str = Field(..., min_length=10, max_length=256)


class ForgotPasswordRequest(BaseModel):
    username: str = Field(..., max_length=128)


class ConfirmForgotPasswordRequest(BaseModel):
    username: str = Field(..., max_length=128)
    confirmation_code: str = Field(..., min_length=4, max_length=32)
    new_password: str = Field(..., min_length=10, max_length=256)
