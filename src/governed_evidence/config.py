from functools import lru_cache
from typing import Literal

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_profile: Literal["local", "aws"] = "local"
    database_url: str = "sqlite:///./governed_evidence.db"
    local_auth_enabled: bool = True
    eager_jobs: bool = True
    object_store_path: str = "./data/objects"
    cors_origins: str = "http://localhost:3000"
    api_port: int = 8000
    aws_region: str = "ap-southeast-2"
    cognito_user_pool_id: str | None = None
    cognito_client_id: str | None = None
    s3_bucket: str | None = None
    archive_bucket: str | None = None
    sqs_queue_url: str | None = None
    aws_endpoint_url: str | None = None

    @model_validator(mode="after")
    def reject_local_auth_in_aws(self) -> "Settings":
        if self.app_profile == "aws" and self.local_auth_enabled:
            msg = "LOCAL_AUTH_ENABLED must be false in the AWS profile"
            raise ValueError(msg)
        if self.app_profile == "aws" and (not self.cognito_user_pool_id or not self.cognito_client_id):
            msg = "COGNITO_USER_POOL_ID and COGNITO_CLIENT_ID are required in the AWS profile"
            raise ValueError(msg)
        if self.app_profile == "aws" and self.eager_jobs:
            msg = "EAGER_JOBS must be false in the AWS profile"
            raise ValueError(msg)
        if self.app_profile == "aws" and (not self.s3_bucket or not self.sqs_queue_url):
            msg = "S3_BUCKET and SQS_QUEUE_URL are required in the AWS profile"
            raise ValueError(msg)
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
