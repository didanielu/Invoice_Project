from __future__ import annotations

from typing import List

from aws_lambda_powertools.metrics import MetricUnit
from botocore.exceptions import ClientError

from ..exceptions import ConflictError, NotFoundError
from ..models.company import CompanyCreate, CompanyResponse, CompanyUpdate
from ..models.common import CompanyStatus
from ..observability import logger, metrics, tracer
from ..repositories.company_repository import CompanyRepository
from ..utils import identifiers


class CompanyService:
    def __init__(self, repository: CompanyRepository):
        self.repository = repository

    @tracer.capture_method
    def create_company(self, payload: CompanyCreate) -> CompanyResponse:
        company_id = identifiers.company_id()
        item = {"CompanyId": company_id, **payload.model_dump()}
        try:
            self.repository.create(item)
        except ClientError as err:
            if err.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise ConflictError(f"Company {company_id} already exists") from err
            raise
        metrics.add_metric("CompanyCreated", MetricUnit.Count, 1)
        logger.info("Company created", company_id=company_id, company_name=payload.name)
        return CompanyResponse(**item)

    @tracer.capture_method
    def get_company(self, company_id: str) -> CompanyResponse:
        item = self.repository.get(company_id)
        if not item:
            raise NotFoundError(f"Company {company_id} not found")
        return CompanyResponse(**item)

    @tracer.capture_method
    def update_company(
        self, company_id: str, payload: CompanyUpdate
    ) -> CompanyResponse:
        current = self.repository.get(company_id)
        if not current:
            raise NotFoundError(f"Company {company_id} not found")
        updates = payload.model_dump(exclude_none=True)
        if not updates:
            return CompanyResponse(**current)
        updated = self.repository.update(company_id, updates)
        logger.info(
            "Company updated", company_id=company_id, changes=list(updates.keys())
        )
        return CompanyResponse(**updated)

    @tracer.capture_method
    def delete_company(self, company_id: str) -> None:
        current = self.repository.get(company_id)
        if not current:
            raise NotFoundError(f"Company {company_id} not found")
        self.repository.update(company_id, {"status": CompanyStatus.DELETED.value})
        metrics.add_metric("CompanyDeleted", MetricUnit.Count, 1)
        logger.info("Company deleted", company_id=company_id)

    @tracer.capture_method
    def list_companies(
        self, status: CompanyStatus | None = None
    ) -> List[CompanyResponse]:
        items = self.repository.list(status.value if status else None)
        return [CompanyResponse(**item) for item in items]
