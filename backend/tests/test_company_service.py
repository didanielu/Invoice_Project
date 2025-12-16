from __future__ import annotations

import boto3
import pytest
from moto import mock_aws

from src.exceptions import NotFoundError
from src.models.common import Address, CompanyStatus
from src.models.company import CompanyCreate, CompanyUpdate
from src.repositories.company_repository import CompanyRepository
from src.services.company_service import CompanyService


@pytest.fixture
def dynamodb_resource():
    with mock_aws():
        resource = boto3.resource("dynamodb", region_name="us-east-1")
        resource.create_table(
            TableName="Company-test",
            KeySchema=[{"AttributeName": "CompanyId", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "CompanyId", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        yield resource


def build_company_payload() -> CompanyCreate:
    return CompanyCreate(
        name="Acme",
        fullname="Acme Corporation",
        email="info@acme.com",
        phone="+52-55-0000",
        logo=None,
        status="ACTIVE",
        address=Address(
            street="Main 123",
            city="CDMX",
            state="CDMX",
            postal_code="01000",
            country="MX",
        ),
    )


def test_create_company_returns_prefixed_id(dynamodb_resource):
    repo = CompanyRepository("Company-test", dynamodb_resource)
    service = CompanyService(repo)

    result = service.create_company(build_company_payload())

    assert result.company_id.startswith("COMPANY#")
    stored = repo.get(result.company_id)
    assert stored["name"] == "Acme"


def test_get_company_not_found(dynamodb_resource):
    repo = CompanyRepository("Company-test", dynamodb_resource)
    service = CompanyService(repo)

    with pytest.raises(NotFoundError):
        service.get_company("COMPANY#missing")


def test_update_company_applies_changes(dynamodb_resource):
    repo = CompanyRepository("Company-test", dynamodb_resource)
    service = CompanyService(repo)
    created = service.create_company(build_company_payload())

    payload = CompanyUpdate(name="New Name", status=CompanyStatus.BLOCKED)
    updated = service.update_company(created.company_id, payload)

    assert updated.name == "New Name"
    assert updated.status == CompanyStatus.BLOCKED


def test_delete_company_marks_deleted(dynamodb_resource):
    repo = CompanyRepository("Company-test", dynamodb_resource)
    service = CompanyService(repo)
    created = service.create_company(build_company_payload())

    service.delete_company(created.company_id)

    stored = repo.get(created.company_id)
    assert stored["status"] == CompanyStatus.DELETED.value


def test_list_companies_filters_by_status(dynamodb_resource):
    repo = CompanyRepository("Company-test", dynamodb_resource)
    service = CompanyService(repo)
    service.create_company(build_company_payload())
    inactive_payload = build_company_payload()
    inactive_payload.status = CompanyStatus.INACTIVE
    service.create_company(inactive_payload)

    result = service.list_companies(CompanyStatus.INACTIVE)

    assert len(result) == 1
    assert result[0].status == CompanyStatus.INACTIVE
