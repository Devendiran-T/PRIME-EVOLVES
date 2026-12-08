"""Abstract base classes for payout gateway providers."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any


@dataclass(slots=True)
class PayoutDestinationVerificationResult:
    """Result of verifying payout destination ownership."""

    verified: bool
    status: str  # VERIFIED | PENDING_VERIFICATION | FAILED
    verification_reference: str
    reason: str | None = None


@dataclass(slots=True)
class PayoutCreationResult:
    """Result of submitting a payout instruction to a provider."""

    provider_payout_reference: str
    status: str  # PROCESSING | COMPLETED | FAILED
    raw_metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class PayoutStatusResult:
    """Provider payout status query result."""

    withdrawal_reference: str
    provider_payout_reference: str | None
    status: str
    failure_reason: str | None = None


@dataclass(slots=True)
class ParsedPayoutWebhookEvent:
    """Normalized payout provider webhook event."""

    provider_event_id: str
    event_type: str
    withdrawal_reference: str
    provider_payout_reference: str | None
    status: str
    amount: Decimal
    currency: str
    failure_reason: str | None = None
    raw_payload: dict[str, Any] = field(default_factory=dict)


class BasePayoutProvider(ABC):
    """Provider-agnostic payout contract."""

    provider_code: str
    environment: str

    @abstractmethod
    def get_supported_methods(self) -> list[dict[str, Any]]:
        """Return supported sandbox payout method definitions."""

    @abstractmethod
    def validate_destination(
        self, *, category: str, details: dict[str, Any], currency: str
    ) -> tuple[str, str]:
        """Validate destination fields and return (destination_type, masked_destination)."""

    @abstractmethod
    def verify_destination(
        self, *, destination_id: int, masked_destination: str, details: dict[str, Any]
    ) -> PayoutDestinationVerificationResult:
        """Perform provider sandbox ownership verification."""

    @abstractmethod
    def create_payout(
        self,
        *,
        withdrawal_reference: str,
        amount: Decimal,
        currency: str,
        masked_destination: str,
    ) -> PayoutCreationResult:
        """Submit payout instruction to sandbox provider."""

    @abstractmethod
    def get_payout_status(
        self, *, withdrawal_reference: str, provider_payout_reference: str | None
    ) -> PayoutStatusResult:
        """Query current payout status from provider."""

    @abstractmethod
    def verify_webhook_signature(
        self, *, raw_body: bytes, signature_header: str | None
    ) -> bool:
        """Cryptographically verify incoming payout webhook signature."""

    @abstractmethod
    def process_payout_event(self, payload: dict[str, Any]) -> ParsedPayoutWebhookEvent:
        """Normalize incoming payout webhook payload."""

    @abstractmethod
    def cancel_payout(
        self, *, withdrawal_reference: str, provider_payout_reference: str | None
    ) -> bool:
        """Cancel an unfinalized payout if supported."""
