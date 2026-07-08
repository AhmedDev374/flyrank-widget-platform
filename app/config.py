"""
Centralized application configuration, loaded from environment variables.
"""
from functools import lru_cache
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Database
    DATABASE_URL: str = "sqlite:///./widget_platform.db"

    # JWT
    JWT_SECRET_KEY: str = "dev-secret-key-do-not-use-in-production"
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # CORS
    CORS_ALLOW_ORIGINS: str = "*"

    # Public URL used when generating embed snippets
    PUBLIC_BASE_URL: str = "http://localhost:8000"

    # Rate limiting
    RATE_LIMIT_MAX_REQUESTS: int = 5
    RATE_LIMIT_WINDOW_SECONDS: int = 60

    # Geo providers
    GEO_PROVIDER_1_ENABLED: bool = True
    GEO_PROVIDER_2_ENABLED: bool = True
    GEO_PROVIDER_3_ENABLED: bool = True

    # Side effects
    NOTIFICATIONS_ENABLED: bool = True
    SMTP_SIMULATE_FAILURE: bool = False

    # Submission validation
    MAX_SUBMISSION_PAYLOAD_BYTES: int = 10240

    @property
    def cors_origins_list(self) -> List[str]:
        if self.CORS_ALLOW_ORIGINS.strip() == "*":
            return ["*"]
        return [o.strip() for o in self.CORS_ALLOW_ORIGINS.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
