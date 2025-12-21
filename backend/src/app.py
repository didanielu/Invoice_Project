from __future__ import annotations

from functools import lru_cache
from typing import TypedDict

import boto3
from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver
from pydantic import ValidationError

from .config import get_settings
from .exceptions import ServiceError
from .observability import logger
from .repositories.company_repository import CompanyRepository
from .repositories.company_user_repository import CompanyUserRepository
from .repositories.user_repository import UserRepository
from .repositories.auth_attempt_repository import AuthAttemptRepository
from .repositories.runtime_config_repository import RuntimeConfigRepository
from .routes.auth import register_auth_routes
from .routes.companies import register_company_routes
from .routes.health import register_health_route
from .routes.docs import register_docs_route
from .routes.users import register_user_routes
from .routes.feature_flags import register_feature_flags_route
from .routes.runtime_config import register_runtime_config_route
from .routes.idempotency import register_idempotency_route
from .services.auth_service import AuthService
from .services.cognito_service import CognitoService
from .services.company_service import CompanyService
from .services.company_user_service import CompanyUserService
from .services.user_service import UserService
from .utils.responses import error_response


class ApplicationDependencies(TypedDict):
    company_service: CompanyService
    user_service: UserService
    company_user_service: CompanyUserService
    auth_service: AuthService
    auth_attempt_repository: AuthAttemptRepository | None
    runtime_config_repository: RuntimeConfigRepository | None


SETTINGS = get_settings()


@lru_cache
def _build_dependencies() -> ApplicationDependencies:
    dynamodb_resource = boto3.resource("dynamodb", region_name=SETTINGS.region_name)

    company_repository = CompanyRepository(
        SETTINGS.company_table_name, dynamodb_resource
    )
    user_repository = UserRepository(SETTINGS.user_table_name, dynamodb_resource)
    company_user_repository = CompanyUserRepository(
        SETTINGS.company_user_table_name, dynamodb_resource
    )
    auth_attempt_repository: AuthAttemptRepository | None = None
    if SETTINGS.auth_attempts_table_name:
        auth_attempt_repository = AuthAttemptRepository(
            SETTINGS.auth_attempts_table_name, dynamodb_resource
        )
    runtime_config_repository: RuntimeConfigRepository | None = None
    if SETTINGS.runtime_config_table_name:
        runtime_config_repository = RuntimeConfigRepository(
            SETTINGS.runtime_config_table_name, dynamodb_resource
        )
    cognito_service = CognitoService(SETTINGS.cognito_user_pool_id)

    company_service = CompanyService(company_repository)
    user_service = UserService(user_repository, cognito_service)
    company_user_service = CompanyUserService(
        company_user_repository, company_repository, user_repository
    )
    auth_service = AuthService(
        SETTINGS.cognito_user_pool_id,
        SETTINGS.cognito_user_pool_client_id,
        attempt_repository=auth_attempt_repository,
        max_login_attempts=SETTINGS.auth_max_login_attempts,
    )
    return {
        "company_service": company_service,
        "user_service": user_service,
        "company_user_service": company_user_service,
        "auth_service": auth_service,
        "auth_attempt_repository": auth_attempt_repository,
        "runtime_config_repository": runtime_config_repository,
    }


def _register_exception_handlers(app: APIGatewayRestResolver) -> None:
    @app.exception_handler(ServiceError)
    def handle_service_error(ex: ServiceError):
        logger.error(ex.message)
        return error_response(message=ex.message, status_code=ex.status_code)

    @app.exception_handler(ValidationError)
    def handle_validation_error(ex: ValidationError):
        logger.warning("Validation error", errors=ex.errors())
        return error_response("Validation error", status_code=400, details=ex.errors())

    @app.exception_handler(Exception)
    def handle_unexpected_error(ex: Exception):
        logger.exception("Unexpected error")
        return error_response("Internal server error", status_code=500)


def create_app(
    *,
    include_companies: bool = False,
    include_users: bool = False,
    include_auth: bool = False,
    include_health: bool = False,
    include_docs: bool = False,
    include_feature_flags: bool = False,
    include_runtime_config: bool = False,
    include_idempotency: bool = False,
) -> APIGatewayRestResolver:
    deps = _build_dependencies()
    app = APIGatewayRestResolver()
    _register_exception_handlers(app)
    if include_health:
        register_health_route(app)
    if include_docs:
        register_docs_route(app)

    if include_companies:
        register_company_routes(
            app, deps["company_service"], deps["company_user_service"]
        )
    if include_users:
        register_user_routes(app, deps["user_service"], deps["company_user_service"])
    if include_auth:
        register_auth_routes(app, deps["auth_service"])
    if include_feature_flags:
        register_feature_flags_route(app)
    if include_runtime_config:
        register_runtime_config_route(app, deps["runtime_config_repository"])
    if include_idempotency:
        register_idempotency_route(app)
    return app
