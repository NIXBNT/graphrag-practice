from functools import lru_cache
from typing import Literal

from pydantic import SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LOCAL_ADMIN_CONTEXT_SIGNING_SECRET = "local-admin-context-secret-not-for-production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_profile: Literal["local", "aws"] = "local"
    database_url: str = "sqlite:///./governed_evidence.db"
    local_auth_enabled: bool = True
    eager_jobs: bool = True
    object_store_path: str = "./data/objects"
    corpus_root: str = "./corpus/generated/release-2026.07.1"
    golden_cases_path: str = "./corpus/scenarios/golden-cases.json"
    cors_origins: str = "http://localhost:3000"
    api_port: int = 8000
    aws_region: str = "ap-southeast-2"
    cognito_user_pool_id: str | None = None
    cognito_client_id: str | None = None
    admin_context_signing_secret: str = LOCAL_ADMIN_CONTEXT_SIGNING_SECRET
    s3_bucket: str | None = None
    archive_bucket: str | None = None
    sqs_queue_url: str | None = None
    aws_endpoint_url: str | None = None
    llm_provider: Literal["auto", "fake", "openai", "anthropic", "bedrock"] = "auto"
    llm_profile: Literal["auto", "fake", "live"] = "auto"
    llm_fake_mode: Literal["success", "transient_once", "failure", "ungrounded"] = "success"
    openai_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None
    anthropic_model: str = "claude-sonnet-4-5-20250929"
    bedrock_text_model_id: str = "au.anthropic.claude-sonnet-4-5-20250929-v1:0"
    bedrock_embedding_model_id: str = "amazon.titan-embed-text-v2:0"
    llm_extraction_model: str = "deterministic-fake-extraction-v1"
    llm_classification_model: str = "deterministic-fake-classification-v1"
    llm_investigation_model: str = "gpt-5-2025-08-07"
    llm_report_model: str = "deterministic-fake-report-v1"
    llm_investigation_reasoning_effort: Literal["minimal", "low", "medium", "high"] = "low"
    llm_investigation_max_input_tokens: int = 6000
    llm_investigation_max_output_tokens: int = 800
    llm_investigation_timeout_seconds: float = 30.0
    llm_investigation_max_retries: int = 2
    llm_investigation_max_concurrency: int = 2
    llm_investigation_max_cost_usd: float = 0.25
    llm_investigation_daily_spend_usd: float = 2.0
    llm_investigation_input_usd_per_million: float = 1.25
    llm_investigation_output_usd_per_million: float = 10.0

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
        if self.app_profile == "aws" and (
            self.admin_context_signing_secret == LOCAL_ADMIN_CONTEXT_SIGNING_SECRET
            or len(self.admin_context_signing_secret) < 32
        ):
            raise ValueError("An explicit ADMIN_CONTEXT_SIGNING_SECRET of at least 32 characters is required in AWS")
        if self.app_profile == "aws" and self.llm_provider == "auto":
            self.llm_provider = "bedrock"
            self.llm_profile = "live"
        elif self.llm_provider == "auto":
            if self.openai_api_key:
                self.llm_provider = "openai"
                self.llm_profile = "live"
            elif self.anthropic_api_key:
                self.llm_provider = "anthropic"
                self.llm_profile = "live"
            else:
                self.llm_provider = "fake"
                self.llm_profile = "fake"
        if self.llm_provider in {"openai", "anthropic", "bedrock"} and self.llm_profile != "live":
            raise ValueError("Live providers require the explicit LLM_PROFILE=live opt-in")
        if self.llm_provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when LLM_PROVIDER=openai")
        if self.llm_provider == "anthropic" and not self.anthropic_api_key:
            raise ValueError("ANTHROPIC_API_KEY is required when LLM_PROVIDER=anthropic")
        configured_models = (
            self.llm_extraction_model,
            self.llm_classification_model,
            self.llm_investigation_model,
            self.llm_report_model,
        )
        if any(not model.strip() or "latest" in model.lower() for model in configured_models):
            raise ValueError("Workflow model IDs must be explicit and must not use a latest alias")
        positive_limits = (
            self.llm_investigation_max_input_tokens,
            self.llm_investigation_max_output_tokens,
            self.llm_investigation_timeout_seconds,
            self.llm_investigation_max_concurrency,
            self.llm_investigation_max_cost_usd,
            self.llm_investigation_daily_spend_usd,
        )
        if any(limit <= 0 for limit in positive_limits) or self.llm_investigation_max_retries < 0:
            raise ValueError("Investigation LLM budgets must be positive and retries must be non-negative")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
