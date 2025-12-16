from aws_lambda_powertools.event_handler.api_gateway import APIGatewayRestResolver

from ..utils.responses import success_response


def register_health_route(app: APIGatewayRestResolver) -> None:
    @app.get("/health")
    def health_check():
        return success_response({"status": "ok"})
