"""Sandbox-only payout provider adapter with HMAC-SHA256 verification."""

import hashlib
import hmac
import secrets
from decimal import Decimal
from typing import Any

from app.core.config import get_settings
from app.modules.payouts.base_provider import (
    BasePayoutProvider,
    ParsedPayoutWebhookEvent,
    PayoutCreationResult,
    PayoutDestinationVerificationResult,
    PayoutStatusResult,
)


class SandboxPayoutProvider(BasePayoutProvider):
    """Test-mode payout provider simulating bank, UPI, and digital wallet payouts."""

    provider_code = "SANDBOX_PAY"
    environment = "SANDBOX"

    def _secret_bytes(self) -> bytes:
        return get_settings().sandbox_payout_webhook_secret.encode("utf-8")

    def sign_payload(self, raw_body: bytes) -> str:
        """Compute HMAC-SHA256 hex digest for sandbox payout callbacks."""
        return hmac.new(self._secret_bytes(), raw_body, hashlib.sha256).hexdigest()

    def get_supported_methods(self) -> list[dict[str, Any]]:
        return [
            {
                "method_code": "SANDBOX_BANK_PAYOUT",
                "method_name": "Sandbox Bank Transfer (ACH / SEPA Test)",
                "category": "BANK_TRANSFER",
                "supported_currencies": ["USD", "EUR", "GBP"],
                "minimum_amount": Decimal("20.00"),
                "maximum_amount": Decimal("10000.00"),
                "fee_configuration": {"type": "FLAT", "value": "2.00"},
                "processing_time": "1–2 mins (Sandbox)",
                "verification_required": True,
                "sort_order": 1,
            },
            {
                "method_code": "SANDBOX_UPI_PAYOUT",
                "method_name": "Sandbox UPI Payout (Test VPA)",
                "category": "UPI",
                "supported_currencies": ["USD"],
                "minimum_amount": Decimal("10.00"),
                "maximum_amount": Decimal("5000.00"),
                "fee_configuration": {"type": "PERCENT", "value": "0.50"},
                "processing_time": "Instant (Sandbox)",
                "verification_required": True,
                "sort_order": 2,
            },
            {
                "method_code": "SANDBOX_EWALLET_PAYOUT",
                "method_name": "Sandbox Digital Wallet Payout",
                "category": "EWALLET",
                "supported_currencies": ["USD", "EUR"],
                "minimum_amount": Decimal("10.00"),
                "maximum_amount": Decimal("5000.00"),
                "fee_configuration": {"type": "PERCENT", "value": "1.00"},
                "processing_time": "Instant (Sandbox)",
                "verification_required": True,
                "sort_order": 3,
            },
            {
                "method_code": "SANDBOX_INTL_WIRE",
                "method_name": "Sandbox International Bank Payout (SWIFT Test)",
                "category": "INTERNATIONAL_BANK",
                "supported_currencies": ["USD", "EUR", "GBP"],
                "minimum_amount": Decimal("50.00"),
                "maximum_amount": Decimal("10000.00"),
                "fee_configuration": {"type": "FLAT", "value": "5.00"},
                "processing_time": "5–10 mins (Sandbox)",
                "verification_required": True,
                "sort_order": 4,
            },
        ]

    def validate_destination(
        self, *, category: str, details: dict[str, Any], currency: str
    ) -> tuple[str, str]:
        cat = category.upper()
        if cat in {"BANK_TRANSFER", "INTERNATIONAL_BANK"}:
            acct = str(details.get("account_number") or "").strip()
            confirm_acct = str(details.get("confirm_account_number") or "").strip()
            bank_name = str(details.get("bank_name") or "").strip()
            routing = str(details.get("routing_code") or "").strip()
            if len(acct) < 6 or acct != confirm_acct:
                raise ValueError("Account number and confirmation must match (min 6 chars).")
            if not bank_name or not routing:
                raise ValueError("Bank name and IFSC / routing identifier are required.")
            masked = f"{bank_name} ••••{acct[-4:]} ({currency})"
            return cat, masked

        if cat == "UPI":
            upi_id = str(details.get("upi_id") or "").strip()
            if "@" not in upi_id or len(upi_id) < 5:
                raise ValueError("Valid UPI ID (e.g. name@bank) is required.")
            handle, domain = upi_id.split("@", 1)
            prefix = handle[:2] if len(handle) > 2 else handle[:1]
            masked = f"{prefix}***@{domain}"
            return "UPI", masked

        wallet_ref = str(details.get("wallet_identifier") or "").strip()
        if len(wallet_ref) < 4:
            raise ValueError("Wallet identifier / email is required (min 4 chars).")
        masked = f"Wallet ••••{wallet_ref[-4:]}"
        return cat, masked

    def verify_destination(
        self, *, destination_id: int, masked_destination: str, details: dict[str, Any]
    ) -> PayoutDestinationVerificationResult:
        _ = (destination_id, masked_destination)
        if str(details.get("simulate_fail") or "").lower() == "true":
            return PayoutDestinationVerificationResult(
                verified=False,
                status="FAILED",
                verification_reference=f"sbx_vfy_fail_{secrets.token_hex(4)}",
                reason="Sandbox simulated ownership verification failure.",
            )
        return PayoutDestinationVerificationResult(
            verified=True,
            status="VERIFIED",
            verification_reference=f"sbx_vfy_{secrets.token_hex(6)}",
        )

    def create_payout(
        self,
        *,
        withdrawal_reference: str,
        amount: Decimal,
        currency: str,
        masked_destination: str,
    ) -> PayoutCreationResult:
        payout_ref = f"sbx_po_{secrets.token_hex(8)}"
        return PayoutCreationResult(
            provider_payout_reference=payout_ref,
            status="PROCESSING",
            raw_metadata={
                "sandbox": True,
                "withdrawal_reference": withdrawal_reference,
                "amount": str(amount),
                "currency": currency,
                "masked_destination": masked_destination,
            },
        )

    def get_payout_status(
        self, *, withdrawal_reference: str, provider_payout_reference: str | None
    ) -> PayoutStatusResult:
        return PayoutStatusResult(
            withdrawal_reference=withdrawal_reference,
            provider_payout_reference=provider_payout_reference,
            status="PROCESSING",
        )

    def verify_webhook_signature(
        self, *, raw_body: bytes, signature_header: str | None
    ) -> bool:
        if not signature_header:
            return False
        provided = signature_header.strip()
        if provided.startswith("sha256="):
            provided = provided[len("sha256="):]
        expected = self.sign_payload(raw_body)
        return hmac.compare_digest(expected, provided)

    def process_payout_event(self, payload: dict[str, Any]) -> ParsedPayoutWebhookEvent:
        event_id = str(payload.get("event_id") or "").strip()
        event_type = str(payload.get("event_type") or "").strip().upper()
        withdrawal_reference = str(payload.get("withdrawal_reference") or "").strip()
        payout_ref = payload.get("provider_payout_reference")
        status = str(payload.get("status") or "").strip().upper()
        amount = Decimal(str(payload.get("amount") or "0"))
        currency = str(payload.get("currency") or "USD").strip().upper()
        failure_reason = payload.get("failure_reason")

        if not event_id or not withdrawal_reference or not status:
            raise ValueError("Payout webhook payload missing required fields.")

        return ParsedPayoutWebhookEvent(
            provider_event_id=event_id,
            event_type=event_type or f"PAYOUT_{status}",
            withdrawal_reference=withdrawal_reference,
            provider_payout_reference=str(payout_ref) if payout_ref else None,
            status=status,
            amount=amount,
            currency=currency,
            failure_reason=str(failure_reason) if failure_reason else None,
            raw_payload=payload,
        )

    def cancel_payout(
        self, *, withdrawal_reference: str, provider_payout_reference: str | None
    ) -> bool:
        _ = (withdrawal_reference, provider_payout_reference)
        return True
