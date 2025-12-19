from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

from ..exceptions import BadRequestError
from ..models.common import CompanyStatus
from ..models.company import CompanyCreate, CompanyUpdate
from ..services.company_service import CompanyService
from ..services.company_user_service import CompanyUserService
from ..utils.idempotency import require_idempotency_key
from ..utils.feature_flags import require_feature_flag
from ..utils.responses import success_response


def register_company_routes(
    app: APIGatewayRestResolver,
    company_service: CompanyService,
    company_user_service: CompanyUserService,
) -> None:
    @app.post("/companies")
    def create_company():
        require_idempotency_key(app)
        payload = CompanyCreate(**app.current_event.json_body)
        company = company_service.create_company(payload)
        return success_response(company.model_dump(by_alias=True), status_code=201)

    @app.get("/companies/<company_id>")
    def get_company(company_id: str):
        company = company_service.get_company(company_id)
        return success_response(company.model_dump(by_alias=True))

    @app.put("/companies/<company_id>")
    def update_company(company_id: str):
        require_idempotency_key(app)
        payload = CompanyUpdate(**app.current_event.json_body)
        company = company_service.update_company(company_id, payload)
        return success_response(company.model_dump(by_alias=True))

    @app.delete("/companies/<company_id>")
    def delete_company(company_id: str):
        require_idempotency_key(app)
        company_service.delete_company(company_id)
        return success_response({"message": "Company deleted"})

    @app.get("/companies")
    def list_companies():
        status_param = app.current_event.get_query_string_value(
            name="status", default_value=None
        )
        try:
            status = CompanyStatus(status_param) if status_param else None
        except ValueError as exc:
            raise BadRequestError("Invalid status filter") from exc
        companies = company_service.list_companies(status)
        return success_response(
            [company.model_dump(by_alias=True) for company in companies]
        )

    @app.post("/companies/<company_id>/users")
    def link_user(company_id: str):
        require_feature_flag(app, "companies.link_users")
        require_idempotency_key(app)
        payload = app.current_event.json_body or {}
        user_id = payload.get("user_id")
        if not user_id:
            raise BadRequestError("user_id is required")
        company_user_service.add_user_to_company(company_id, user_id)
        return success_response({"message": "User linked to company"}, status_code=201)

    @app.get("/companies/<company_id>/users")
    def list_company_users(company_id: str):
        users = company_user_service.list_users_for_company(company_id)
        return success_response([user.model_dump(by_alias=True) for user in users])
