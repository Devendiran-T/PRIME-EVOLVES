"""Abstract execution provider contract and normalized lifecycle models (PRD 10)."""

from abc import ABC, abstractmethod
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field

ExecutionOrderStatus = Literal[
    "CREATED",
    "VALIDATING",
    "VALIDATED",
    "PENDING_PROVIDER",
    "ACCEPTED",
    "REJECTED",
    "PARTIALLY_FILLED",
    "FILLED",
    "CANCEL_PENDING",
    "CANCELLED",
    "EXPIRED",
    "FAILED",
]

HealthStatus = Literal["ONLINE", "DEGRADED", "OFFLINE", "DISABLED", "NOT_CONFIGURED"]


class ProviderCapability(BaseModel):
    supports_market_data: bool = False
    supports_execution: bool = False
    supports_paper_orders: bool = False
    supports_cancellation: bool = False
    supports_partial_fills: bool = False


class ProviderHealthCheckResult(BaseModel):
    provider_code: str
    service_type: Literal["MARKET_DATA", "EXECUTION"]
    status: HealthStatus
    latency_ms: int | None = None
    error_code: str | None = None
    message: str | None = None
    checked_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class NormalizedExecutionRequest(BaseModel):
    provider_symbol: str
    market_mode: Literal["LIVE", "OTC"]
    environment: Literal["PAPER", "SANDBOX", "PRODUCTION"] = "PAPER"
    order_type: Literal["MARKET", "LIMIT", "FIXED_EXPIRY"] = "MARKET"
    direction: Literal["CALL", "PUT"]
    amount: Decimal
    expiry_seconds: int | None = None
    reference_price: Decimal | None = None
    idempotency_key: str


class NormalizedExecutionResponse(BaseModel):
    accepted: bool
    status: ExecutionOrderStatus
    provider_order_id: str | None = None
    provider_event_id: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    timestamp_utc: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: dict[str, Any] = Field(default_factory=dict)


class BaseExecutionProvider(ABC):
    """Contract distinguishing market-data access from authorized order execution."""

    def __init__(
        self,
        *,
        code: str,
        name: str,
        environment: Literal["SANDBOX", "PRODUCTION"] = "SANDBOX",
        capabilities: ProviderCapability | None = None,
    ) -> None:
        self.code = code
        self.name = name
        self.environment = environment
        self.capabilities = capabilities or ProviderCapability()
        self._connected = False
        self._authenticated = False

    @abstractmethod
    async def connect(self) -> bool:
        """Establish session with provider sandbox/production endpoint."""

    @abstractmethod
    async def disconnect(self) -> None:
        """Gracefully close provider connection."""

    @abstractmethod
    async def authenticate(self) -> bool:
        """Authenticate adapter credentials without exposing secrets."""

    @abstractmethod
    async def health_check(self) -> ProviderHealthCheckResult:
        """Verify live connectivity and execution capability."""

    async def submit_order(
        self, request: NormalizedExecutionRequest
    ) -> NormalizedExecutionResponse:
        return NormalizedExecutionResponse(
            accepted=False,
            status="FAILED",
            error_code="UNSUPPORTED_CAPABILITY",
            error_message=f"Provider '{self.code}' does not support order submission.",
        )

    async def get_order_status(
        self, provider_order_id: str
    ) -> NormalizedExecutionResponse:
        return NormalizedExecutionResponse(
            accepted=False,
            status="FAILED",
            provider_order_id=provider_order_id,
            error_code="UNSUPPORTED_CAPABILITY",
            error_message=f"Provider '{self.code}' does not support order status queries.",
        )

    async def cancel_order(
        self, provider_order_id: str
    ) -> NormalizedExecutionResponse:
        return NormalizedExecutionResponse(
            accepted=False,
            status="FAILED",
            provider_order_id=provider_order_id,
            error_code="UNSUPPORTED_CAPABILITY",
            error_message=f"Provider '{self.code}' does not support order cancellation.",
        )

    async def get_account_status(self) -> dict[str, Any]:
        return {
            "supported": False,
            "error_code": "UNSUPPORTED_CAPABILITY",
            "message": f"Provider '{self.code}' does not expose account balances.",
        }
