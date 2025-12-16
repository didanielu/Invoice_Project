from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .common import UserStatus


class UserBase(BaseModel):
    username: str = Field(..., max_length=64)
    name: str = Field(..., max_length=128)
    lastname: str = Field(..., max_length=128)
    email: EmailStr
    phone: str = Field(..., max_length=32)
    status: UserStatus = UserStatus.PENDING

    @field_validator("username", "name", "lastname", "phone", mode="before")
    @classmethod
    def normalize_strings(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


class UserCreate(UserBase):
    pass


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=128)
    lastname: str | None = Field(default=None, max_length=128)
    phone: str | None = Field(default=None, max_length=32)
    status: UserStatus | None = None


class UserModel(UserBase):
    user_id: str = Field(..., alias="UserId")
    cognito_user_id: str | None = Field(default=None, alias="cognito_user_id")
    cognito_status: str | None = Field(default=None, alias="cognito_status")
    cognito_synced_at: int | None = Field(default=None, alias="cognito_synced_at")

    model_config = ConfigDict(populate_by_name=True)


class UserResponse(UserModel):
    pass
