"""Application configuration and environment validation."""

from decimal import Decimal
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
    password_min_length: int = Field(default=8, ge=8, le=64)
    refresh_token_expire_days: int = Field(default=1, ge=1, le=90)
    refresh_token_remember_expire_days: int = Field(default=30, ge=1, le=90)
    password_reset_expire_minutes: int = Field(default=30, ge=5, le=1440)
    email_verification_expire_hours: int = Field(default=24, ge=1, le=168)
    otp_expire_minutes: int = Field(default=10, ge=1, le=60)
    otp_max_attempts: int = Field(default=5, ge=1, le=10)
    otp_resend_cooldown_seconds: int = Field(default=60, ge=5, le=600)
    otp_max_generations_per_hour: int = Field(default=5, ge=1, le=20)
    email_delivery_enabled: bool = False
    smtp_host: str = ""
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "no-reply@primeevolves.example"
    smtp_use_tls: bool = True
    login_max_attempts: int = Field(default=5, ge=1, le=20)
    login_lockout_minutes: int = Field(default=15, ge=1, le=120)

    # Google OAuth (disabled unless fully configured)
    google_oauth_client_id: str = ""
    google_oauth_client_secret: str = ""
    google_oauth_redirect_uri: str = ""

    # Private File Storage & KYC Policy
    private_storage_dir: str = "./private_storage"
    profile_photo_max_bytes: int = Field(default=2 * 1024 * 1024, ge=65536)
    kyc_document_max_bytes: int = Field(default=10 * 1024 * 1024, ge=131072)
    kyc_address_max_age_days: int = Field(default=90, ge=7, le=365)
    kyc_encryption_key: str = ""
    kyc_restricted_countries: str = "North Korea,Iran"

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

    # Quotex / PyQuotex integration (credentials never exposed via API; demo-only by default)
    quotex_enabled: bool = False
    quotex_email: str = ""
    quotex_password: str = ""
    quotex_host: str = ""
    quotex_lang: str = "en"
    quotex_account_mode: Literal["PRACTICE"] = "PRACTICE"
    quotex_session_dir: str = "./private_storage/quotex"
    quotex_timeout_seconds: int = Field(default=15, ge=3, le=120)
    quotex_otc_enabled: bool = False
    quotex_ssid: str = ""
    quotex_cookies: str = ""
    quotex_user_agent: str = ""

    # Operational safeguards & PRD 10 authorization gates
    real_trading_enabled: bool = False
    live_market_data_enabled: bool = True
    live_account_enabled: bool = False
    live_execution_enabled: bool = False
    production_provider_approved: bool = False
    jurisdiction_approved: bool = False
    production_deposits_enabled: bool = False
    sandbox_payment_enabled: bool = True
    sandbox_webhook_secret: str = "sandbox_webhook_secret_local_only"
    deposit_daily_limit: Decimal = Field(default=Decimal("50000.00"))
    deposit_daily_count_limit: int = Field(default=25, ge=1)
    deposit_require_kyc_for_production: bool = True
    production_withdrawals_enabled: bool = False
    sandbox_payout_enabled: bool = True
    sandbox_payout_webhook_secret: str = "sandbox_payout_webhook_secret_local_only"
    withdrawal_daily_limit: Decimal = Field(default=Decimal("10000.00"))
    withdrawal_monthly_limit: Decimal = Field(default=Decimal("50000.00"))
    withdrawal_daily_count_limit: int = Field(default=10, ge=1)
    withdrawal_require_kyc_for_production: bool = True
    production_promotions_enabled: bool = False
    sandbox_promotions_enabled: bool = True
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
    def google_oauth_enabled(self) -> bool:
        """Return True only when all required Google OAuth credentials are configured."""
        return bool(
            self.google_oauth_client_id.strip()
            and self.google_oauth_client_secret.strip()
            and self.google_oauth_redirect_uri.strip()
        )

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
