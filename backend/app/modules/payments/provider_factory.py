"""Payment provider registry factory enforcing sandbox/production safeguards."""

from fastapi import HTTPException, status

from app.core.config import get_settings
from app.modules.payments.base_provider import BasePaymentProvider
from app.modules.payments.sandbox_provider import SandboxPaymentProvider


def get_payment_provider(provider_code: str) -> BasePaymentProvider:
    """Resolve an authorized payment provider adapter."""
    settings = get_settings()
    code = provider_code.strip().upper()
    if code == "SANDBOX_PAY":
        if not settings.sandbox_payment_enabled:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Sandbox payment gateway is currently disabled.",
            )
        return SandboxPaymentProvider()

    if not settings.production_deposits_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Production payment providers are disabled until authorization.",
        )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Unsupported payment provider: {code}",
    )
