"""Payout provider factory enforcing sandbox/production authorization gates."""

from fastapi import HTTPException, status

from app.core.config import get_settings
from app.modules.payouts.base_provider import BasePayoutProvider
from app.modules.payouts.sandbox_provider import SandboxPayoutProvider


def get_payout_provider(provider_code: str) -> BasePayoutProvider:
    """Resolve an authorized payout provider adapter."""
    settings = get_settings()
    code = provider_code.strip().upper()
    if code == "SANDBOX_PAY":
        if not settings.sandbox_payout_enabled:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Sandbox payout gateway is currently disabled.",
            )
        return SandboxPayoutProvider()

    if not settings.production_withdrawals_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Production payout providers are disabled until authorized.",
        )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Unsupported payout provider: {code}",
    )
