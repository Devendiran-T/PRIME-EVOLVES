"""Sandbox-only payment provider implementation with HMAC-SHA256 verification."""

import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from app.core.config import get_settings
from app.modules.payments.base_provider import (
    BasePaymentProvider,
    ParsedWebhookEvent,
    PaymentSessionResult,
    PaymentVerificationResult,
)


class SandboxPaymentProvider(BasePaymentProvider):
    """Test-mode payment provider for verifying deposit lifecycle safely."""

    provider_code = "SANDBOX_PAY"
    environment = "SANDBOX"

    def _secret_bytes(self) -> bytes:
        settings = get_settings()
        return settings.sandbox_webhook_secret.encode("utf-8")

    def sign_payload(self, raw_body: bytes) -> str:
        """Generate an HMAC-SHA256 signature for server-side sandbox testing."""
        return hmac.new(self._secret_bytes(), raw_body, hashlib.sha256).hexdigest()

    def create_payment_session(
        self,
        *,
        deposit_reference: str,
        amount: Decimal,
        currency: str,
        method_code: str,
        return_url: str | None = None,
    ) -> PaymentSessionResult:
        settings = get_settings()
        session_id = f"sbx_sess_{secrets.token_hex(10)}"
        base_front = (return_url or f"{settings.frontend_url.rstrip('/')}/deposit").split("?")[0]
        checkout_url = (
            f"{base_front}?sandbox_session={session_id}&ref={deposit_reference}"
        )
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
        return PaymentSessionResult(
            provider_session_id=session_id,
            checkout_url=checkout_url,
            status="PENDING_PAYMENT",
            expires_at=expires_at,
            raw_metadata={
                "sandbox": True,
                "provider_code": self.provider_code,
                "method_code": method_code,
                "amount": str(amount),
                "currency": currency,
            },
        )

    def verify_webhook_signature(
        self,
        *,
        raw_body: bytes,
        signature_header: str | None,
    ) -> bool:
        if not signature_header:
            return False
        provided = signature_header.strip()
        if provided.startswith("sha256="):
            provided = provided[len("sha256="):]
        expected = self.sign_payload(raw_body)
        return hmac.compare_digest(expected, provided)

    def parse_webhook_event(self, payload: dict[str, Any]) -> ParsedWebhookEvent:
        event_id = str(payload.get("event_id") or "").strip()
        event_type = str(payload.get("event_type") or "").strip().upper()
        deposit_reference = str(payload.get("deposit_reference") or "").strip()
        provider_tx_id = payload.get("provider_transaction_id")
        status = str(payload.get("status") or "").strip().upper()
        amount = Decimal(str(payload.get("amount") or "0"))
        currency = str(payload.get("currency") or "USD").strip().upper()
        failure_reason = payload.get("failure_reason")

        if not event_id or not deposit_reference or not status:
            raise ValueError("Webhook payload missing required fields")

        return ParsedWebhookEvent(
            provider_event_id=event_id,
            event_type=event_type or f"PAYMENT_{status}",
            deposit_reference=deposit_reference,
            provider_transaction_id=str(provider_tx_id) if provider_tx_id else None,
            status=status,
            amount=amount,
            currency=currency,
            failure_reason=str(failure_reason) if failure_reason else None,
            raw_payload=payload,
        )

    def verify_payment_status(
        self,
        *,
        deposit_reference: str,
        provider_session_id: str | None,
        provider_transaction_id: str | None,
        expected_amount: Decimal,
        expected_currency: str,
        simulated_outcome: str | None = None,
    ) -> PaymentVerificationResult:
        outcome = (simulated_outcome or "SUCCEEDED").upper()
        tx_id = provider_transaction_id or f"sbx_tx_{secrets.token_hex(8)}"
        if outcome == "SUCCEEDED":
            return PaymentVerificationResult(
                deposit_reference=deposit_reference,
                provider_transaction_id=tx_id,
                status="CONFIRMED",
                amount=expected_amount,
                currency=expected_currency,
                verified=True,
                raw_metadata={
                    "provider_session_id": provider_session_id,
                    "sandbox": True,
                },
            )
        if outcome == "FAILED":
            return PaymentVerificationResult(
                deposit_reference=deposit_reference,
                provider_transaction_id=tx_id,
                status="FAILED",
                amount=expected_amount,
                currency=expected_currency,
                verified=False,
                failure_reason="Sandbox simulated payment failure",
                raw_metadata={"provider_session_id": provider_session_id, "sandbox": True},
            )
        return PaymentVerificationResult(
            deposit_reference=deposit_reference,
            provider_transaction_id=tx_id,
            status="EXPIRED" if outcome == "EXPIRED" else "CANCELLED",
            amount=expected_amount,
            currency=expected_currency,
            verified=False,
            failure_reason=f"Sandbox simulated outcome: {outcome}",
            raw_metadata={"provider_session_id": provider_session_id, "sandbox": True},
        )
