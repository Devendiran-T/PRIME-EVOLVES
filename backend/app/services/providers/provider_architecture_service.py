"""PRD 10 provider registry, health monitoring, mapping, normalization, and routing services."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import (
    ConflictException,
    ForbiddenException,
    NotFoundException,
    ValidationException,
)
from app.integrations.execution.base import (
    NormalizedExecutionRequest,
    NormalizedExecutionResponse,
)
from app.integrations.execution.paper_adapter import SandboxPaperExecutionAdapter
from app.integrations.quotex.execution_adapter import QuotexExecutionAdapter
from app.integrations.market_data.base_provider import (
    StandardizedCandle,
    StandardizedQuote,
    ensure_utc,
)
from app.integrations.market_data.provider_registry import (
    MarketDataProviderRegistry,
    get_market_data_registry,
)
from app.models.market import Asset, MarketProvider, ProviderAsset
from app.models.provider_execution import (
    ProviderExecutionEvent,
    ProviderHealthLog,
    ProviderOrderRequest,
)
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.market_repository import MarketRepository
from app.schemas.provider_integration import (
    AuthorizationSafeguardsOut,
    CreateInstrumentMappingRequest,
    InstrumentMappingOut,
    InstrumentSummaryOut,
    PaperOrderCreateRequest,
    PaperOrderListOut,
    PaperOrderOut,
    ProviderCreateRequest,
    ProviderExecutionEventOut,
    ProviderHealthLogOut,
    ProviderHealthSummaryOut,
    ProviderRegistryDetailOut,
    ProviderUpdateRequest,
)
from app.services.market_data.market_data_service import quality_monitor

_paper_adapter = SandboxPaperExecutionAdapter()
_quotex_adapter = QuotexExecutionAdapter()


def get_paper_execution_adapter() -> SandboxPaperExecutionAdapter:
    return _paper_adapter


def get_quotex_execution_adapter() -> QuotexExecutionAdapter:
    return _quotex_adapter


class QuoteValidationService:
    """Validates normalized quotes and OHLCV candles without fabricating missing prices."""

    @staticmethod
    def normalize_and_validate_quote(
        quote: StandardizedQuote, *, expected_market_mode: str | None = None
    ) -> StandardizedQuote:
        validated = quality_monitor.validate_quote(
            quote, expected_market_type=expected_market_mode
        )
        if validated is None:
            raise ValidationException(
                f"Rejected invalid, duplicate, out-of-order, or mismatched quote for {quote.symbol}."
            )
        return validated

    @staticmethod
    def validate_and_normalize_candle(candle: StandardizedCandle) -> StandardizedCandle:
        if (
            candle.open <= Decimal("0")
            or candle.high <= Decimal("0")
            or candle.low <= Decimal("0")
            or candle.close <= Decimal("0")
        ):
            raise ValidationException("OHLC prices must be positive.")
        if candle.high < max(candle.open, candle.close, candle.low):
            raise ValidationException(
                "Malformed OHLC candle: high cannot be below open, close, or low."
            )
        if candle.low > min(candle.open, candle.close, candle.high):
            raise ValidationException(
                "Malformed OHLC candle: low cannot exceed open, close, or high."
            )
        if candle.volume is not None and candle.volume < Decimal("0"):
            raise ValidationException("Candle volume cannot be negative.")
        return candle.model_copy(update={"time": ensure_utc(candle.time)})


class ProviderArchitectureService:
    """Manages provider registry, health telemetry, instrument mappings, and safeguards."""

    def __init__(
        self,
        db: Session,
        md_registry: MarketDataProviderRegistry | None = None,
    ) -> None:
        self.db = db
        self.md_registry = md_registry or get_market_data_registry()
        self.market_repo = MarketRepository(db)
        self.audit_repo = AuditRepository(db)

    @staticmethod
    def get_authorization_safeguards() -> AuthorizationSafeguardsOut:
        s = get_settings()
        return AuthorizationSafeguardsOut(
            live_market_data_enabled=s.live_market_data_enabled,
            live_account_enabled=s.live_account_enabled,
            live_execution_enabled=s.live_execution_enabled,
            production_provider_approved=s.production_provider_approved,
            jurisdiction_approved=s.jurisdiction_approved,
            real_trading_enabled=s.real_trading_enabled,
            paper_routing_enabled=True,
            production_blocked_reason=(
                "Production live execution is disabled until regulatory authorization, jurisdiction approval, and approved production provider contracts are active."
            ),
        )

    def get_provider(self, provider_id: int) -> ProviderRegistryDetailOut:
        p = self.db.get(MarketProvider, provider_id)
        if p is None:
            raise NotFoundException(f"Provider {provider_id} not found.")
        return ProviderRegistryDetailOut.model_validate(p)

    def register_provider(
        self, admin_user: User, payload: ProviderCreateRequest
    ) -> ProviderRegistryDetailOut:
        existing = self.db.scalar(
            select(MarketProvider).where(MarketProvider.code == payload.code)
        )
        if existing is not None:
            raise ConflictException(f"Provider code '{payload.code}' already exists.")
        provider = MarketProvider(
            code=payload.code,
            name=payload.name,
            category_scope=payload.category_scope.upper(),
            market_type=payload.market_type,
            provider_type=payload.provider_type.upper(),
            environment=payload.environment,
            api_base_url=payload.api_base_url,
            ws_endpoint=payload.ws_endpoint,
            auth_type=payload.auth_type,
            status="DISCONNECTED" if payload.is_enabled else "DISABLED",
            is_enabled=payload.is_enabled,
            execution_enabled=False,
        )
        self.db.add(provider)
        self.db.flush()
        self.audit_repo.log(
            actor_user_id=admin_user.id,
            action="PROVIDER_REGISTERED",
            resource_type="market_provider",
            resource_id=provider.code,
            details={"environment": provider.environment, "market_type": provider.market_type},
        )
        self.db.commit()
        self.db.refresh(provider)
        return ProviderRegistryDetailOut.model_validate(provider)

    def update_provider(
        self, admin_user: User, provider_id: int, payload: ProviderUpdateRequest
    ) -> ProviderRegistryDetailOut:
        provider = self.db.get(MarketProvider, provider_id)
        if provider is None:
            raise NotFoundException(f"Provider {provider_id} not found.")
        if payload.name is not None:
            provider.name = payload.name
        if payload.is_enabled is not None:
            provider.is_enabled = payload.is_enabled
            if not payload.is_enabled:
                provider.status = "DISABLED"
        if payload.environment is not None:
            provider.environment = payload.environment
        if payload.api_base_url is not None:
            provider.api_base_url = payload.api_base_url
        if payload.ws_endpoint is not None:
            provider.ws_endpoint = payload.ws_endpoint
        self.audit_repo.log(
            actor_user_id=admin_user.id,
            action="PROVIDER_UPDATED",
            resource_type="market_provider",
            resource_id=provider.code,
            details={"is_enabled": provider.is_enabled, "environment": provider.environment},
        )
        self.db.commit()
        self.db.refresh(provider)
        return ProviderRegistryDetailOut.model_validate(provider)

    async def inspect_provider_health(
        self, provider_id: int, *, record_log: bool = False
    ) -> ProviderHealthSummaryOut:
        provider = self.db.get(MarketProvider, provider_id)
        if provider is None:
            raise NotFoundException(f"Provider {provider_id} not found.")

        now = datetime.now(timezone.utc)
        md_adapter = self.md_registry.get(provider.code)
        md_status = "NOT_CONFIGURED"
        latency_ms: int | None = None
        msg: str | None = None
        error_code: str | None = None

        if not provider.is_enabled:
            md_status = "DISABLED"
            msg = "Provider is disabled in registry."
        elif md_adapter is not None:
            snap = md_adapter.health_snapshot()
            if snap.status == "CONNECTED":
                md_status = "ONLINE"
            elif snap.status in {"STALE", "DELAYED", "CONNECTING"}:
                md_status = "DEGRADED"
            elif snap.status == "UNAVAILABLE":
                md_status = "NOT_CONFIGURED"
            else:
                md_status = "OFFLINE"
            msg = snap.error_message
            error_code = "ADAPTER_UNAVAILABLE" if md_status in {"OFFLINE", "NOT_CONFIGURED"} else None

        exec_status = "DISABLED"
        if provider.execution_enabled and get_settings().live_execution_enabled:
            exec_status = "ONLINE"
        elif provider.environment == "SANDBOX" and provider.code == _paper_adapter.code:
            paper_health = await _paper_adapter.health_check()
            exec_status = paper_health.status
            latency_ms = paper_health.latency_ms

        if record_log:
            self.db.add(
                ProviderHealthLog(
                    provider_id=provider.id,
                    service_type="MARKET_DATA",
                    status=md_status,
                    latency_ms=latency_ms,
                    error_code=error_code,
                    message=msg,
                    checked_at=now,
                )
            )
            self.db.commit()

        error_count = int(
            self.db.scalar(
                select(func.count(ProviderHealthLog.id)).where(
                    ProviderHealthLog.provider_id == provider.id,
                    ProviderHealthLog.status.in_(["OFFLINE", "DEGRADED", "NOT_CONFIGURED"]),
                )
            )
            or 0
        )
        recent = list(
            self.db.scalars(
                select(ProviderHealthLog)
                .where(ProviderHealthLog.provider_id == provider.id)
                .order_by(desc(ProviderHealthLog.checked_at), desc(ProviderHealthLog.id))
                .limit(10)
            ).all()
        )
        return ProviderHealthSummaryOut(
            provider_id=provider.id,
            code=provider.code,
            name=provider.name,
            environment=provider.environment,
            market_type=provider.market_type,
            is_enabled=provider.is_enabled,
            market_data_status=md_status,
            execution_status=exec_status,
            supports_execution=False,
            supports_paper_orders=(provider.environment == "SANDBOX"),
            latency_ms=latency_ms,
            error_count=error_count,
            last_successful_at=provider.last_heartbeat_at,
            last_checked_at=now,
            message=msg,
            recent_logs=[ProviderHealthLogOut.model_validate(r) for r in recent],
        )

    def _to_mapping_out(self, mapping: ProviderAsset, asset: Asset) -> InstrumentMappingOut:
        return InstrumentMappingOut(
            id=mapping.id,
            provider_id=mapping.provider_id,
            provider_code=mapping.provider.code,
            provider_name=mapping.provider.name,
            provider_market_type=mapping.provider.market_type,
            asset_id=asset.id,
            asset_symbol=asset.symbol,
            provider_symbol=mapping.provider_symbol,
            exchange=mapping.exchange,
            price_precision=mapping.price_precision,
            is_primary=mapping.is_primary,
            status=mapping.status,
        )

    def list_instruments(
        self, *, market_mode: str | None = None, category: str | None = None
    ) -> list[InstrumentSummaryOut]:
        assets = self.market_repo.list_assets(
            market_type=market_mode, category=category
        )
        return [
            InstrumentSummaryOut(
                asset_id=a.id,
                symbol=a.symbol,
                display_name=a.display_name,
                category_code=a.category.code if a.category else None,
                market_mode="OTC" if a.market_type == "OTC" else "LIVE",
                is_tradable=a.is_tradable,
                status=a.status,
                price_precision=a.price_precision,
                mappings=[
                    self._to_mapping_out(m, a)
                    for m in a.provider_mappings
                    if m.provider is not None
                ],
            )
            for a in assets
        ]

    def get_instrument_detail(self, asset_id: int) -> InstrumentSummaryOut:
        asset = self.market_repo.get_asset_by_id(asset_id)
        if asset is None:
            raise NotFoundException(f"Instrument {asset_id} not found.")
        return InstrumentSummaryOut(
            asset_id=asset.id,
            symbol=asset.symbol,
            display_name=asset.display_name,
            category_code=asset.category.code if asset.category else None,
            market_mode="OTC" if asset.market_type == "OTC" else "LIVE",
            is_tradable=asset.is_tradable,
            status=asset.status,
            price_precision=asset.price_precision,
            mappings=[
                self._to_mapping_out(m, asset)
                for m in asset.provider_mappings
                if m.provider is not None
            ],
        )

    def add_instrument_mapping(
        self, admin_user: User, asset_id: int, payload: CreateInstrumentMappingRequest
    ) -> InstrumentMappingOut:
        asset = self.market_repo.get_asset_by_id(asset_id)
        if asset is None:
            raise NotFoundException(f"Instrument {asset_id} not found.")
        provider = self.db.get(MarketProvider, payload.provider_id)
        if provider is None:
            raise NotFoundException(f"Provider {payload.provider_id} not found.")

        # Strict LIVE / OTC mapping separation
        if provider.market_type != asset.market_type:
            raise ValidationException(
                f"Cross-market mapping prohibited: {asset.symbol} is {asset.market_type} while provider '{provider.code}' is {provider.market_type}."
            )

        existing = self.db.scalar(
            select(ProviderAsset).where(
                ProviderAsset.provider_id == provider.id,
                ProviderAsset.asset_id == asset.id,
            )
        )
        if existing is not None:
            raise ConflictException("Mapping already exists for this provider and instrument.")

        mapping = ProviderAsset(
            provider_id=provider.id,
            asset_id=asset.id,
            provider_symbol=payload.provider_symbol,
            exchange=payload.exchange,
            price_precision=payload.price_precision,
            is_primary=payload.is_primary,
            status=payload.status,
        )
        self.db.add(mapping)
        self.db.flush()
        self.audit_repo.log(
            actor_user_id=admin_user.id,
            action="INSTRUMENT_MAPPED",
            resource_type="provider_asset",
            resource_id=str(mapping.id),
            details={
                "asset": asset.symbol,
                "provider": provider.code,
                "provider_symbol": payload.provider_symbol,
                "market_mode": asset.market_type,
            },
        )
        self.db.commit()
        self.db.refresh(mapping)
        return self._to_mapping_out(mapping, asset)


class OrderRoutingService:
    """Safeguarded order routing service (Paper/Sandbox only; production permanently blocked)."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.market_repo = MarketRepository(db)
        self.audit_repo = AuditRepository(db)

    @staticmethod
    def assert_production_blocked() -> None:
        s = get_settings()
        if not (
            s.real_trading_enabled
            and s.live_account_enabled
            and s.live_execution_enabled
            and s.production_provider_approved
            and s.jurisdiction_approved
        ):
            raise ForbiddenException(
                "Production live execution is disabled until all legal, jurisdictional, and provider approval safeguards are active."
            )

    def _record_event(
        self,
        order_req: ProviderOrderRequest,
        *,
        event_type: str,
        previous_status: str | None,
        new_status: str,
        provider_event_id: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> None:
        now = datetime.now(timezone.utc)
        order_req.status = new_status
        self.db.add(
            ProviderExecutionEvent(
                order_request_id=order_req.id,
                provider_event_id=provider_event_id,
                event_type=event_type,
                previous_status=previous_status,
                new_status=new_status,
                event_payload=payload,
                event_timestamp=now,
                created_at=now,
            )
        )
        self.db.flush()

    async def route_paper_order(
        self,
        user: User,
        payload: PaperOrderCreateRequest,
        *,
        ip_address: str | None = None,
    ) -> PaperOrderOut:
        if payload.environment == "PRODUCTION":
            self.audit_repo.log(
                actor_user_id=user.id,
                action="PRODUCTION_ORDER_BLOCKED",
                resource_type="provider_order_request",
                resource_id=payload.idempotency_key,
                ip_address=ip_address,
                details={"asset_id": payload.asset_id, "market_mode": payload.market_mode},
            )
            self.db.commit()
            self.assert_production_blocked()

        existing = self.db.scalar(
            select(ProviderOrderRequest).where(
                ProviderOrderRequest.user_id == user.id,
                ProviderOrderRequest.idempotency_key == payload.idempotency_key,
            )
        )
        if existing is not None:
            return PaperOrderOut.model_validate(existing)

        asset = self.market_repo.get_asset_by_id(payload.asset_id)
        if asset is None or not asset.is_active:
            raise NotFoundException("Instrument not found or inactive.")
        if asset.market_type != payload.market_mode:
            raise ValidationException(
                f"Market mode mismatch: {asset.symbol} is {asset.market_type}, not {payload.market_mode}."
            )

        mapping = next(
            (
                m
                for m in asset.provider_mappings
                if (payload.provider_id is None and m.is_primary)
                or (payload.provider_id is not None and m.provider_id == payload.provider_id)
            ),
            None,
        )
        if mapping is None or mapping.provider is None or mapping.status != "ACTIVE":
            raise ValidationException(
                f"No active provider mapping found for {asset.symbol} ({payload.market_mode})."
            )
        if not mapping.provider.is_enabled:
            raise ValidationException(
                f"Provider '{mapping.provider.code}' is disabled."
            )

        order_req = ProviderOrderRequest(
            user_id=user.id,
            provider_id=mapping.provider_id,
            asset_id=asset.id,
            environment="PAPER" if payload.environment == "PAPER" else "SANDBOX",
            market_mode=payload.market_mode,
            order_type=payload.order_type,
            direction=payload.direction,
            amount=payload.amount,
            expiry_seconds=payload.expiry_seconds,
            order_payload=payload.model_dump(mode="json"),
            idempotency_key=payload.idempotency_key,
            status="CREATED",
        )
        self.db.add(order_req)
        self.db.flush()
        self._record_event(
            order_req,
            event_type="ORDER_CREATED",
            previous_status=None,
            new_status="CREATED",
            payload={"symbol": asset.symbol, "environment": order_req.environment},
        )
        self._record_event(
            order_req,
            event_type="ORDER_VALIDATED",
            previous_status="CREATED",
            new_status="VALIDATED",
        )
        self._record_event(
            order_req,
            event_type="ROUTED_TO_SANDBOX_PROVIDER",
            previous_status="VALIDATED",
            new_status="PENDING_PROVIDER",
        )

        adapter = (
            get_quotex_execution_adapter()
            if mapping.provider.code.startswith("quotex")
            else get_paper_execution_adapter()
        )
        resp: NormalizedExecutionResponse = await adapter.submit_order(
            NormalizedExecutionRequest(
                provider_symbol=mapping.provider_symbol,
                market_mode=payload.market_mode,
                environment="PAPER",
                order_type=payload.order_type,
                direction=payload.direction,
                amount=payload.amount,
                expiry_seconds=payload.expiry_seconds,
                idempotency_key=payload.idempotency_key,
            )
        )
        order_req.provider_order_id = resp.provider_order_id
        order_req.error_code = resp.error_code
        order_req.error_message = resp.error_message
        self._record_event(
            order_req,
            event_type=f"PROVIDER_{resp.status}",
            previous_status="PENDING_PROVIDER",
            new_status=resp.status,
            provider_event_id=resp.provider_event_id,
            payload={"accepted": resp.accepted, "error_code": resp.error_code},
        )
        self.audit_repo.log(
            actor_user_id=user.id,
            action="PAPER_ORDER_ROUTED",
            resource_type="provider_order_request",
            resource_id=str(order_req.id),
            ip_address=ip_address,
            details={"status": resp.status, "provider_order_id": resp.provider_order_id},
        )
        self.db.commit()
        self.db.refresh(order_req)
        return PaperOrderOut.model_validate(order_req)

    def list_paper_orders(self, user: User, *, limit: int = 50) -> PaperOrderListOut:
        rows = list(
            self.db.scalars(
                select(ProviderOrderRequest)
                .where(ProviderOrderRequest.user_id == user.id)
                .order_by(desc(ProviderOrderRequest.created_at), desc(ProviderOrderRequest.id))
                .limit(limit)
            ).all()
        )
        return PaperOrderListOut(
            items=[PaperOrderOut.model_validate(r) for r in rows],
            total=len(rows),
        )

    def get_paper_order(self, user: User, order_id: int) -> PaperOrderOut:
        row = self.db.get(ProviderOrderRequest, order_id)
        if row is None:
            raise NotFoundException("Paper order request not found.")
        if row.user_id != user.id:
            raise ForbiddenException("You are not authorized to access this order.")
        return PaperOrderOut.model_validate(row)

    async def cancel_paper_order(self, user: User, order_id: int) -> PaperOrderOut:
        row = self.db.get(ProviderOrderRequest, order_id)
        if row is None:
            raise NotFoundException("Paper order request not found.")
        if row.user_id != user.id:
            raise ForbiddenException("You are not authorized to cancel this order.")
        if not row.provider_order_id:
            raise ValidationException("Order has no provider reference to cancel.")

        provider_obj = self.db.get(MarketProvider, row.provider_id)
        adapter = (
            get_quotex_execution_adapter()
            if provider_obj is not None and provider_obj.code.startswith("quotex")
            else get_paper_execution_adapter()
        )
        resp = await adapter.cancel_order(row.provider_order_id)
        if resp.status != "CANCELLED":
            raise ValidationException(resp.error_message or "Unable to cancel paper order.")

        prev = row.status
        self._record_event(
            row,
            event_type="PROVIDER_CANCELLED",
            previous_status=prev,
            new_status="CANCELLED",
            provider_event_id=resp.provider_event_id,
        )
        self.db.commit()
        self.db.refresh(row)
        return PaperOrderOut.model_validate(row)
