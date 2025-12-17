from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

from ..exceptions import BadRequestError
from ..models.common import UserStatus
from ..models.user import UserCreate, UserUpdate
from ..services.company_user_service import CompanyUserService
from ..services.user_service import UserService
from ..utils.idempotency import require_idempotency_key
from ..utils.responses import success_response


def register_user_routes(
    app: APIGatewayRestResolver,
    user_service: UserService,
    company_user_service: CompanyUserService,
) -> None:
    @app.post("/users")
    def create_user():
        require_idempotency_key(app)
        payload = UserCreate(**app.current_event.json_body)
        user = user_service.create_user(payload)
        return success_response(user.model_dump(by_alias=True), status_code=201)

    @app.get("/users/<user_id>")
    def get_user(user_id: str):
        user = user_service.get_user(user_id)
        return success_response(user.model_dump(by_alias=True))

    @app.put("/users/<user_id>")
    def update_user(user_id: str):
        require_idempotency_key(app)
        payload = UserUpdate(**app.current_event.json_body)
        user = user_service.update_user(user_id, payload)
        return success_response(user.model_dump(by_alias=True))

    @app.delete("/users/<user_id>")
    def delete_user(user_id: str):
        require_idempotency_key(app)
        user_service.delete_user(user_id)
        return success_response({"message": "User deleted"})

    @app.get("/users")
    def list_users():
        status_param = app.current_event.get_query_string_value(
            name="status", default_value=None
        )
        try:
            status = UserStatus(status_param) if status_param else None
        except ValueError as exc:
            raise BadRequestError("Invalid status filter") from exc
        users = user_service.list_users(status)
        return success_response([user.model_dump(by_alias=True) for user in users])

    @app.get("/users/<user_id>/companies")
    def list_user_companies(user_id: str):
        companies = company_user_service.list_companies_for_user(user_id)
        return success_response(
            [company.model_dump(by_alias=True) for company in companies]
        )
