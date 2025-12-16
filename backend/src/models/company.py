from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from .common import Address, CompanyStatus


class CompanyBase(BaseModel):
    name: str = Field(..., max_length=128)
    fullname: str = Field(..., max_length=256)
    email: EmailStr
    phone: str = Field(..., max_length=32)
    logo: str | None = Field(default=None, max_length=512)
    status: CompanyStatus = CompanyStatus.ACTIVE
    address: Address

    @field_validator("name", "fullname", "phone", "logo", mode="before")
    @classmethod
    def normalize_strings(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


class CompanyCreate(CompanyBase):
    pass


class CompanyUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=128)
    fullname: str | None = Field(default=None, max_length=256)
    email: EmailStr | None = None
    phone: str | None = Field(default=None, max_length=32)
    logo: str | None = Field(default=None, max_length=512)
    status: CompanyStatus | None = None
    address: Address | None = None


class CompanyModel(CompanyBase):
    company_id: str = Field(..., alias="CompanyId")

    model_config = ConfigDict(populate_by_name=True)


class CompanyResponse(CompanyModel):
    pass
