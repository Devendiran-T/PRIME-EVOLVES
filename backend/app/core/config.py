"""Application configuration and environment validation."""

from functools import lru_cache
from typing import Literal
from urllib.parse import quote_plus

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralized, environment-driven application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = Field(default="Veltrix Markets", min_length=1)
    app_env: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # URLs & CORS
    frontend_url: str = "http://localhost:5173"
    backend_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,http://127.0.0.1:3000"

    # MySQL
    mysql_host: str = "localhost"
    mysql_port: int = Field(default=3306, ge=1, le=65535)
    mysql_database: str = "veltrix_trading"
    mysql_username: str = "veltrix_user"
    mysql_password: str = "change_me_mysql_password"
    database_url: str = ""

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Security / JWT
    jwt_secret: str = Field(
        default="change_me_jwt_secret_minimum_32_characters_long",
        min_length=16,
    )
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = Field(default=30, ge=1, le=1440)
    refresh_token_expire_days: int = Field(default=1, ge=1, le=90)
    refresh_token_remember_expire_days: int = Field(default=30, ge=1, le=90)
    password_reset_expire_minutes: int = Field(default=30, ge=5, le=1440)
    email_verification_expire_hours: int = Field(default=24, ge=1, le=168)
    email_delivery_enabled: bool = False
    login_max_attempts: int = Field(default=5, ge=1, le=20)
    login_lockout_minutes: int = Field(default=15, ge=1, le=120)

    # Provider selection & credentials (placeholders only; never exposed via API)
    live_forex_provider: str = ""
    live_crypto_provider: str = "coinbase_public"
    live_commodities_provider: str = ""
    live_stocks_provider: str = ""
    live_indices_provider: str = ""
    otc_provider: str = ""

    forex_provider_api_key: str = ""
    crypto_provider_api_key: str = ""
    commodities_provider_api_key: str = ""
    stocks_provider_api_key: str = ""
    indices_provider_api_key: str = ""
    otc_provider_api_key: str = ""
    quote_stale_threshold_seconds: int = Field(default=30, ge=5, le=3600)

    # Operational safeguards
    real_trading_enabled: bool = False
    rate_limit_requests_per_minute: int = Field(default=120, ge=1)
    ws_max_connections_per_user: int = Field(default=5, ge=1, le=50)
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    @model_validator(mode="after")
    def validate_security_and_urls(self) -> "Settings":
        """Validate critical startup invariants."""
        if self.app_env == "production":
            if "change_me" in self.jwt_secret or len(self.jwt_secret) < 32:
                raise ValueError(
                    "JWT_SECRET must be set to a strong secret (>=32 chars) in production."
                )
            if "change_me" in self.mysql_password:
                raise ValueError("MYSQL_PASSWORD must be configured in production.")
        if not self.redis_url.startswith(("redis://", "rediss://", "unix://")):
            raise ValueError("REDIS_URL must be a valid Redis connection URI.")
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        """Return parsed list of allowed CORS origins."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def sqlalchemy_database_uri(self) -> str:
        """Build SQLAlchemy database URI from DATABASE_URL or MySQL settings."""
        if self.database_url:
            return self.database_url
        user = quote_plus(self.mysql_username)
        password = quote_plus(self.mysql_password)
        return (
            f"mysql+pymysql://{user}:{password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
            "?charset=utf8mb4"
        )


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
