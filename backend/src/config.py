from functools import lru_cache
from pydantic import BaseModel
import os


class Settings(BaseModel):
    env_name: str = os.getenv("ENV_NAME", "qa")
    company_table_name: str = os.getenv("COMPANY_TABLE_NAME", "")
    user_table_name: str = os.getenv("USER_TABLE_NAME", "")
    company_user_table_name: str = os.getenv("COMPANY_USER_TABLE_NAME", "")
    idempotency_table_name: str = os.getenv("IDEMPOTENCY_TABLE_NAME", "")
    idempotency_hmac_secret: str = os.getenv(
        "IDEMPOTENCY_HMAC_SECRET", "idempotency_hmac_secret"
    )
    cognito_user_pool_id: str = os.getenv("COGNITO_USER_POOL_ID", "")
    cognito_user_pool_client_id: str = os.getenv("COGNITO_USER_POOL_CLIENT_ID", "")
    region_name: str | None = os.getenv("AWS_REGION") or os.getenv("AWS_DEFAULT_REGION")


@lru_cache
def get_settings() -> Settings:
    return Settings()
