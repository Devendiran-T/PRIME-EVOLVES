"""PyQuotex execution adapter implementing BaseExecutionProvider (DEMO / PRACTICE only)."""

from __future__ import annotations

import time
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from pyquotex.utils.account_type import AccountType

from app.core.config import get_settings
from app.core.logging import get_logger
from app.integrations.execution.base import (
    BaseExecutionProvider,
    NormalizedExecutionRequest,
    NormalizedExecutionResponse,
    ProviderCapability,
    ProviderHealthCheckResult,
)
from app.integrations.quotex.client_manager import (
    QuotexConnectionManager,
    get_quotex_connection_manager,
)

logger = get_logger(__name__)


class QuotexExecutionAdapter(BaseExecutionProvider):
    """Broker execution adapter for PyQuotex restricted to PRACTICE (DEMO) mode."""

    def __init__(self, manager: QuotexConnectionManager | None = None) -> None:
        super().__init__(
            code="quotex_demo",
            name="Quotex Demo Broker Adapter",
            environment="SANDBOX",
            capabilities=ProviderCapability(
                supports_market_data=True,
                supports_execution=True,
                supports_paper_orders=True,
                supports_cancellation=False,
                supports_partial_fills=False,
            ),
        )
        self._manager = manager or get_quotex_connection_manager()

    async def connect(self) -> bool:
        ok = await self._manager.connect()
        self._connected = ok
        self._authenticated = ok
        return ok

    async def disconnect(self) -> None:
        await self._manager.disconnect()
        self._connected = False
        self._authenticated = False

    async def authenticate(self) -> bool:
        ok = await self._manager.connect()
        self._authenticated = ok
        return ok

    async def health_check(self) -> ProviderHealthCheckResult:
        if not self._manager.is_configured:
            return ProviderHealthCheckResult(
                provider_code=self.code,
                service_type="EXECUTION",
                status="NOT_CONFIGURED",
                message="Quotex integration is disabled or credentials are not configured.",
            )

        started = time.perf_counter()
        ok = await self._manager.check_health()
        latency_ms = int((time.perf_counter() - started) * 1000)
        if not ok:
            return ProviderHealthCheckResult(
                provider_code=self.code,
                service_type="EXECUTION",
                status="OFFLINE",
                latency_ms=latency_ms,
                error_code="CONNECTION_FAILED",
                message=self._manager.last_error or "Quotex connection unavailable.",
            )

        return ProviderHealthCheckResult(
            provider_code=self.code,
            service_type="EXECUTION",
            status="ONLINE",
            latency_ms=latency_ms,
            message="Connected to Quotex in PRACTICE (DEMO) mode.",
        )

    async def submit_order(
        self, request: NormalizedExecutionRequest
    ) -> NormalizedExecutionResponse:
        """Submit a DEMO/PRACTICE binary option order via PyQuotex."""
        settings = get_settings()

        # Safety Gate: never allow production/real-money execution through this adapter
        if request.environment == "PRODUCTION" or settings.real_trading_enabled:
            return NormalizedExecutionResponse(
                accepted=False,
                status="REJECTED",
                error_code="PRODUCTION_EXECUTION_BLOCKED",
                error_message="Real-money / production execution is disabled.",
            )

        if request.amount <= Decimal("0"):
            return NormalizedExecutionResponse(
                accepted=False,
                status="REJECTED",
                error_code="INVALID_AMOUNT",
                error_message="Order amount must be positive.",
            )

        client = await self._manager.get_client()
        if client is None:
            return NormalizedExecutionResponse(
                accepted=False,
                status="FAILED",
                error_code="BROKER_UNAVAILABLE",
                error_message=self._manager.last_error or "Quotex client is not connected.",
            )

        duration = request.expiry_seconds if request.expiry_seconds and request.expiry_seconds > 0 else 60
        direction = "call" if request.direction == "CALL" else "put"

        try:
            client.set_account_mode("PRACTICE")
            ok, payload = await client.buy(
                float(request.amount),
                request.provider_symbol,
                direction,
                duration,
                time_mode="TIME",
            )
        except Exception as exc:  # noqa: BLE001
            logger.error("Quotex submit_order error: %s", exc)
            return NormalizedExecutionResponse(
                accepted=False,
                status="FAILED",
                error_code="BROKER_EXCEPTION",
                error_message=str(exc),
            )

        if not ok:
            return NormalizedExecutionResponse(
                accepted=False,
                status="REJECTED",
                error_code="BROKER_REJECTED",
                error_message=str(payload),
            )

        provider_order_id: str | None = None
        if isinstance(payload, dict) and payload.get("id") is not None:
            provider_order_id = str(payload["id"])

        if not provider_order_id:
            # Never claim trade execution unless provider confirmation ID exists
            return NormalizedExecutionResponse(
                accepted=False,
                status="FAILED",
                error_code="MISSING_CONFIRMATION_ID",
                error_message="Broker did not return a confirmed order ID.",
            )

        return NormalizedExecutionResponse(
            accepted=True,
            status="ACCEPTED",
            provider_order_id=provider_order_id,
            provider_event_id=f"qx-{provider_order_id}",
            timestamp_utc=datetime.now(timezone.utc),
            metadata={
                "account_mode": "PRACTICE",
                "asset": request.provider_symbol,
                "direction": direction,
                "duration": duration,
                "idempotency_key": request.idempotency_key,
            },
        )

    async def get_order_status(
        self, provider_order_id: str
    ) -> NormalizedExecutionResponse:
        """Check non-blocking cached status or trade outcome for a Quotex order."""
        client = await self._manager.get_client()
        if client is None or client.api is None:
            return NormalizedExecutionResponse(
                accepted=False,
                status="FAILED",
                provider_order_id=provider_order_id,
                error_code="BROKER_UNAVAILABLE",
                error_message="Quotex client is not connected.",
            )

        cached = client.api.listinfodata.get(provider_order_id)
        if cached and cached.get("game_state") == 1:
            return NormalizedExecutionResponse(
                accepted=True,
                status="FILLED",
                provider_order_id=provider_order_id,
                metadata={
                    "outcome": cached.get("win", "loss"),
                    "profit": cached.get("profit", 0),
                },
            )

        return NormalizedExecutionResponse(
            accepted=True,
            status="ACCEPTED",
            provider_order_id=provider_order_id,
            metadata={"state": "OPEN_OR_PENDING_SETTLEMENT"},
        )

    async def get_account_status(self) -> dict[str, Any]:
        """Return PRACTICE (DEMO) account balance and connection state."""
        status = self._manager.get_status_summary()
        balance = await self._manager.get_demo_balance() if self._manager.is_configured else None
        return {
            "supported": True,
            "provider_code": self.code,
            "account_mode": "PRACTICE",
            "demo_balance": str(balance) if balance is not None else None,
            **status,
        }

    async def get_trade_history(self, page_number: int = 1) -> list[dict[str, Any]]:
        """Retrieve DEMO account trade history from PyQuotex."""
        client = await self._manager.get_client()
        if client is None:
            return []
        try:
            raw = await client.get_trader_history(AccountType.DEMO, page_number)
            if isinstance(raw, dict):
                data = raw.get("data", [])
                return data if isinstance(data, list) else []
            if isinstance(raw, list):
                return raw
            return []
        except Exception as exc:  # noqa: BLE001
            logger.warning("Quotex get_trader_history failed: %s", exc)
            return []
