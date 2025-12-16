from enum import Enum
from pydantic import BaseModel, EmailStr, Field, field_validator


class Address(BaseModel):
    street: str = Field(..., max_length=128)
    city: str = Field(..., max_length=64)
    state: str = Field(..., max_length=64)
    postal_code: str = Field(..., max_length=16)
    country: str = Field(..., max_length=64)

    @field_validator("street", "city", "state", "postal_code", "country", mode="before")
    @classmethod
    def strip_values(cls, value: str):
        if isinstance(value, str):
            return value.strip()
        return value


class CompanyStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    DELETED = "DELETED"
    BLOCKED = "BLOCKED"


class UserStatus(str, Enum):
    ACTIVE = "ACTIVE"
    BLOCKED = "BLOCKED"
    PENDING = "PENDING"
    DELETED = "DELETED"


class ContactInfo(BaseModel):
    email: EmailStr
    phone: str = Field(..., max_length=32)
