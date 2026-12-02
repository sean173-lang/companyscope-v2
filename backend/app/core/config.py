"""Validated application settings."""

from functools import lru_cache
from typing import Literal

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="COMPANYSCOPE_",
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    env: str = "development"
    api_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://localhost:5173", "http://127.0.0.1:5173"]
    )
    database_url: str | None = Field(default=None, repr=False, exclude=True)
    migration_database_url: str | None = Field(default=None, repr=False, exclude=True)
    database_sslmode: Literal[
        "disable", "allow", "prefer", "require", "verify-ca", "verify-full"
    ] = "verify-full"
    database_sslrootcert: str | None = None
    log_level: str = "INFO"

    # Provider credentials and endpoints are loaded only by this server process.
    openai_api_key: SecretStr | None = Field(default=None, repr=False, exclude=True)
    openai_research_model: str = "gpt-4o-mini"
    corporate_intelligence_input_token_budget: int = Field(default=9000, ge=1000, le=16000)
    corporate_intelligence_output_token_budget: int = Field(default=3500, ge=500, le=6000)
    openregister_api_key: SecretStr | None = Field(default=None, repr=False, exclude=True)
    openregister_base_url: AnyHttpUrl = "https://api.openregister.de"
    companies_house_api_key: SecretStr | None = Field(default=None, repr=False, exclude=True)
    tavily_api_key: SecretStr | None = Field(default=None, repr=False, exclude=True)
    langsmith_api_key: SecretStr | None = Field(default=None, repr=False, exclude=True)
    langsmith_endpoint: AnyHttpUrl = "https://api.smith.langchain.com"
    langsmith_project: str = "companyscope"
    n8n_api_key: SecretStr | None = Field(default=None, repr=False, exclude=True)
    n8n_base_url: AnyHttpUrl | None = None
    gnews_api_key: SecretStr | None = Field(default=None, repr=False, exclude=True)

    # Asymmetric signing keys are fetched from Supabase JWKS. The legacy shared
    # secret is optional and remains server-side for projects still using HS256.
    supabase_url: AnyHttpUrl | None = None
    supabase_jwt_secret: SecretStr | None = Field(default=None, repr=False, exclude=True)

    @field_validator("cors_origins")
    @classmethod
    def validate_cors_origins(cls, value: list[str]) -> list[str]:
        """Ensure configured browser origins are explicit and safe for credentialed CORS."""
        if not value or "*" in value:
            raise ValueError("CORS origins must be an explicit non-empty list")
        return [origin.rstrip("/") for origin in value]

    @model_validator(mode="after")
    def validate_credential_endpoints(self) -> "Settings":
        secure_urls = {
            "openregister_base_url": self.openregister_base_url,
            "langsmith_endpoint": self.langsmith_endpoint,
        }
        if self.supabase_url is not None:
            secure_urls["supabase_url"] = self.supabase_url
        if any(url.scheme != "https" for url in secure_urls.values()):
            raise ValueError("Provider and Supabase endpoints must use HTTPS")
        if self.n8n_base_url is not None and self.n8n_base_url.scheme != "https":
            if self.n8n_base_url.host not in {"localhost", "127.0.0.1", "::1"}:
                raise ValueError("Remote n8n endpoints must use HTTPS")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
