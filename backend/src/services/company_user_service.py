from __future__ import annotations

from typing import List

from aws_lambda_powertools.metrics import MetricUnit
from botocore.exceptions import ClientError

from ..exceptions import ConflictError, NotFoundError
from ..models.company import CompanyResponse
from ..models.user import UserResponse
from ..observability import logger, metrics, tracer
from ..repositories.company_repository import CompanyRepository
from ..repositories.company_user_repository import CompanyUserRepository
from ..repositories.user_repository import UserRepository


class CompanyUserService:
    def __init__(
        self,
        junction_repo: CompanyUserRepository,
        company_repo: CompanyRepository,
        user_repo: UserRepository,
    ):
        self.junction_repo = junction_repo
        self.company_repo = company_repo
        self.user_repo = user_repo

    @tracer.capture_method
    def add_user_to_company(self, company_id: str, user_id: str) -> None:
        if not self.company_repo.get(company_id):
            raise NotFoundError(f"Company {company_id} not found")
        if not self.user_repo.get(user_id):
            raise NotFoundError(f"User {user_id} not found")
        try:
            self.junction_repo.link(company_id, user_id)
        except ClientError as err:
            if err.response["Error"]["Code"] == "ConditionalCheckFailedException":
                raise ConflictError(
                    f"User {user_id} already linked to company {company_id}"
                ) from err
            raise
        metrics.add_metric("CompanyUserLinked", MetricUnit.Count, 1)
        logger.info("User linked to company", company_id=company_id, user_id=user_id)

    @tracer.capture_method
    def list_users_for_company(self, company_id: str) -> List[UserResponse]:
        if not self.company_repo.get(company_id):
            raise NotFoundError(f"Company {company_id} not found")
        relations = self.junction_repo.list_users(company_id)
        users = []
        for rel in relations:
            user = self.user_repo.get(rel["UserId"])
            if user:
                users.append(UserResponse(**user))
        return users

    @tracer.capture_method
    def list_companies_for_user(self, user_id: str) -> List[CompanyResponse]:
        if not self.user_repo.get(user_id):
            raise NotFoundError(f"User {user_id} not found")
        relations = self.junction_repo.list_companies_for_user(user_id)
        companies = []
        for rel in relations:
            company = self.company_repo.get(rel["CompanyId"])
            if company:
                companies.append(CompanyResponse(**company))
        return companies
