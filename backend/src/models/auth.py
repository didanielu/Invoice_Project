from __future__ import annotations

from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    username: str = Field(..., max_length=128)
    password: str = Field(..., min_length=6, max_length=256)


class LogoutRequest(BaseModel):
    access_token: str | None = Field(default=None, max_length=4096)
    username: str | None = Field(default=None, max_length=128)
