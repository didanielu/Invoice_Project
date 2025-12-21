from functools import lru_cache
from pydantic import BaseModel
import os


class Settings(BaseModel):
    env_name: str = os.getenv("ENV_NAME", "qa")
    company_table_name: str = os.getenv("COMPANY_TABLE_NAME", "")
    user_table_name: str = os.getenv("USER_TABLE_NAME", "")
    company_user_table_name: str = os.getenv("COMPANY_USER_TABLE_NAME", "")
    feature_flags_table_name: str = os.getenv("FEATURE_FLAGS_TABLE_NAME", "")
    feature_flags_tenant_claim: str = os.getenv(
        "FEATURE_FLAGS_TENANT_CLAIM", "custom:company_id"
    )
    feature_flags_plan_claim: str = os.getenv(
        "FEATURE_FLAGS_PLAN_CLAIM", "custom:plan_id"
    )
    feature_flags_tenant_header: str = os.getenv(
        "FEATURE_FLAGS_TENANT_HEADER", "x-company-id"
    )
    feature_flags_plan_header: str = os.getenv("FEATURE_FLAGS_PLAN_HEADER", "x-plan-id")
    idempotency_table_name: str = os.getenv("IDEMPOTENCY_TABLE_NAME", "")
    idempotency_hmac_secret: str = os.getenv(
        "IDEMPOTENCY_HMAC_SECRET", "idempotency_hmac_secret"
    )
    auth_attempts_table_name: str = os.getenv("AUTH_ATTEMPTS_TABLE_NAME", "")
    auth_max_login_attempts: int = int(os.getenv("AUTH_MAX_LOGIN_ATTEMPTS", "3"))
    runtime_config_table_name: str = os.getenv("RUNTIME_CONFIG_TABLE_NAME", "")
    cognito_user_pool_id: str = os.getenv("COGNITO_USER_POOL_ID", "")
    cognito_user_pool_client_id: str = os.getenv("COGNITO_USER_POOL_CLIENT_ID", "")
    region_name: str | None = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION")


@lru_cache
def get_settings() -> Settings:
    return Settings()
