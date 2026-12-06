"""Configuration validation tests."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_default_settings_disable_real_trading() -> None:
    settings = Settings(app_env="development")
    assert settings.real_trading_enabled is False


def test_production_rejects_placeholder_secrets() -> None:
    with pytest.raises(ValidationError):
        Settings(
            app_env="production",
            jwt_secret="change_me_jwt_secret_minimum_32_characters_long",
            mysql_password="strong_password",
        )


def test_invalid_redis_url_rejected() -> None:
    with pytest.raises(ValidationError):
        Settings(redis_url="http://localhost:6379")
