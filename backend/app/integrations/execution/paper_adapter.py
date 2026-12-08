"""Sandbox / paper-trading execution adapter (PRD 10)."""

import time
from datetime import datetime, timezone
from decimal import Decimal
from uuid import uuid4

from app.integrations.execution.base import (
    BaseExecutionProvider,
    NormalizedExecutionRequest,
    NormalizedExecutionResponse,
    ProviderCapability,
    ProviderHealthCheckResult,
)


class SandboxPaperExecutionAdapter(BaseExecutionProvider):
    """Non-production paper-order adapter for testing order routing and lifecycle tracking."""

    def __init__(self, *, code: str = "paper_sandbox", name: str = "PRIME Paper Sandbox") -> None:
        super().__init__(
            code=code,
            name=name,
            environment="SANDBOX",
            capabilities=ProviderCapability(
                supports_market_data=False,
                supports_execution=False,
                supports_paper_orders=True,
                supports_cancellation=True,
                supports_partial_fills=False,
            ),
        )
        self._orders: dict[str, NormalizedExecutionResponse] = {}
        self._simulated_down = False

    def set_simulated_availability(self, available: bool) -> None:
        self._simulated_down = not available

    async def connect(self) -> bool:
        if self._simulated_down:
            self._connected = False
            return False
        self._connected = True
        return True

    async def disconnect(self) -> None:
        self._connected = False
        self._authenticated = False

    async def authenticate(self) -> bool:
        if self._simulated_down:
            self._authenticated = False
            return False
        self._authenticated = True
        return True

    async def health_check(self) -> ProviderHealthCheckResult:
        start = time.perf_counter()
        if self._simulated_down:
            return ProviderHealthCheckResult(
                provider_code=self.code,
                service_type="EXECUTION",
                status="OFFLINE",
                latency_ms=None,
                error_code="PROVIDER_UNAVAILABLE",
                message="Sandbox paper adapter is disconnected.",
            )
        elapsed_ms = max(1, int((time.perf_counter() - start) * 1000))
        return ProviderHealthCheckResult(
            provider_code=self.code,
            service_type="EXECUTION",
            status="ONLINE",
            latency_ms=elapsed_ms,
            message="Paper/sandbox execution routing ready (non-monetary).",
        )

    async def submit_order(
        self, request: NormalizedExecutionRequest
    ) -> NormalizedExecutionResponse:
        if request.environment == "PRODUCTION":
            return NormalizedExecutionResponse(
                accepted=False,
                status="REJECTED",
                error_code="PRODUCTION_DISABLED",
                error_message="Production execution is blocked. Paper/sandbox routing only.",
            )
        if self._simulated_down:
            return NormalizedExecutionResponse(
                accepted=False,
                status="FAILED",
                error_code="PROVIDER_UNAVAILABLE",
                error_message="Sandbox provider is currently unavailable.",
            )
        if request.amount <= Decimal("0"):
            return NormalizedExecutionResponse(
                accepted=False,
                status="REJECTED",
                error_code="INVALID_ORDER",
                error_message="Paper order amount must be positive.",
            )

        provider_order_id = f"PPR-{uuid4().hex[:12].upper()}"
        provider_event_id = f"EVT-{uuid4().hex[:10].upper()}"
        resp = NormalizedExecutionResponse(
            accepted=True,
            status="ACCEPTED",
            provider_order_id=provider_order_id,
            provider_event_id=provider_event_id,
            timestamp_utc=datetime.now(timezone.utc),
            metadata={
                "environment": "PAPER",
                "provider_symbol": request.provider_symbol,
                "market_mode": request.market_mode,
                "direction": request.direction,
                "amount": str(request.amount),
            },
        )
        self._orders[provider_order_id] = resp
        return resp

    async def get_order_status(
        self, provider_order_id: str
    ) -> NormalizedExecutionResponse:
        if provider_order_id in self._orders:
            return self._orders[provider_order_id]
        return NormalizedExecutionResponse(
            accepted=False,
            status="FAILED",
            provider_order_id=provider_order_id,
            error_code="ORDER_NOT_FOUND",
            error_message="Paper order ID not found in sandbox.",
        )

    async def cancel_order(
        self, provider_order_id: str
    ) -> NormalizedExecutionResponse:
        existing = self._orders.get(provider_order_id)
        if existing is None:
            return NormalizedExecutionResponse(
                accepted=False,
                status="FAILED",
                provider_order_id=provider_order_id,
                error_code="ORDER_NOT_FOUND",
                error_message="Paper order ID not found in sandbox.",
            )
        cancelled = existing.model_copy(
            update={
                "status": "CANCELLED",
                "provider_event_id": f"EVT-{uuid4().hex[:10].upper()}",
                "timestamp_utc": datetime.now(timezone.utc),
            }
        )
        self._orders[provider_order_id] = cancelled
        return cancelled

    async def get_account_status(self) -> dict[str, object]:
        return {
            "supported": True,
            "environment": "SANDBOX",
            "mode": "PAPER_ONLY",
            "real_money": False,
        }
