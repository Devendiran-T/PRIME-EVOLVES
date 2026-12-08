"""Abstract base classes for payment gateway providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Any


@dataclass(slots=True)
class PaymentSessionResult:
    """Result of initiating a checkout session with a payment provider."""

    provider_session_id: str
    checkout_url: str
    status: str
    expires_at: datetime
    raw_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class PaymentVerificationResult:
    """Server-to-server verification result from a payment provider."""

    deposit_reference: str
    provider_transaction_id: str | None
    status: str
    amount: Decimal
    currency: str
    verified: bool
    failure_reason: str | None = None
    raw_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ParsedWebhookEvent:
    """Normalized webhook event payload extracted by a provider."""

    provider_event_id: str
    event_type: str
    deposit_reference: str
    provider_transaction_id: str | None
    status: str
    amount: Decimal
    currency: str
    failure_reason: str | None = None
    raw_payload: dict[str, Any] = field(default_factory=dict)


class BasePaymentProvider(ABC):
    """Provider-agnostic payment gateway contract."""

    provider_code: str
    environment: str

    @abstractmethod
    def create_payment_session(
        self,
        *,
        deposit_reference: str,
        amount: Decimal,
        currency: str,
        method_code: str,
        return_url: str | None = None,
    ) -> PaymentSessionResult:
        """Create a provider payment session for a deposit."""

    @abstractmethod
    def verify_webhook_signature(
        self,
        *,
        raw_body: bytes,
        signature_header: str | None,
    ) -> bool:
        """Verify cryptographic webhook signature before accepting event."""

    @abstractmethod
    def parse_webhook_event(self, payload: dict[str, Any]) -> ParsedWebhookEvent:
        """Normalize provider webhook payload into internal event shape."""

    @abstractmethod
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
        """Query/verify payment status directly with provider."""
