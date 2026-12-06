"""Virtual DEMO wallet, transaction ledger, analytics, and statement export endpoints."""

from datetime import datetime
from decimal import Decimal

from fastapi import APIRouter, Depends, Query, Request, Response
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, require_roles
from app.core.database import get_db
from app.core.exceptions import ForbiddenException
from app.models.user import User
from app.schemas.wallet import (
    AnalyticsRange,
    BalanceHistoryPoint,
    DemoResetRequest,
    DemoResetResponse,
    DemoWalletOut,
    StatementExportRequest,
    StatementPreviewOut,
    WalletAnalyticsOut,
    WalletBalanceOut,
    WalletFilterScope,
    WalletSummaryOut,
    WalletTransactionListResponse,
    WalletTransactionOut,
)
from app.services.wallet.wallet_notification_service import WalletNotificationService
from app.services.wallet.wallet_service import WalletService
from app.services.wallet.wallet_statement_service import WalletStatementService

router = APIRouter(prefix="/wallet", tags=["Wallet"])


class AdminWalletAdjustmentRequest(BaseModel):
    wallet_id: int
    amount: Decimal
    reason: str = Field(..., min_length=3, max_length=255)

    @field_validator("amount")
    @classmethod
    def amount_must_not_be_zero(cls, v: Decimal) -> Decimal:
        if v == Decimal("0"):
            raise ValueError("Adjustment amount cannot be zero.")
        return v


def get_wallet_service(db: Session = Depends(get_db)) -> WalletService:
    return WalletService(db)


@router.get("", response_model=DemoWalletOut)
def get_wallet(
    account_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: WalletService = Depends(get_wallet_service),
) -> DemoWalletOut:
    """Retrieve the authenticated user's virtual DEMO wallet."""
    return service.get_wallet(current_user, account_id)


@router.get("/balance", response_model=WalletBalanceOut)
def get_wallet_balance(
    account_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: WalletService = Depends(get_wallet_service),
) -> WalletBalanceOut:
    """Retrieve authoritative virtual DEMO available, reserved, and total balances."""
    return service.get_balance(current_user, account_id)


@router.get("/summary", response_model=WalletSummaryOut)
def get_wallet_summary(
    account_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: WalletService = Depends(get_wallet_service),
) -> WalletSummaryOut:
    """Retrieve wallet totals, reset eligibility, and ledger reconciliation status."""
    return service.get_summary(current_user, account_id)


@router.post("/demo/reset", response_model=DemoResetResponse)
async def reset_demo_balance(
    payload: DemoResetRequest,
    request: Request,
    account_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: WalletService = Depends(get_wallet_service),
) -> DemoResetResponse:
    """Reset virtual DEMO balance to configured initial amount while preserving ledger."""
    result = service.reset_demo_balance(
        current_user,
        reason=payload.reason,
        account_id=account_id,
        ip_address=request.client.host if request.client else None,
    )
    await WalletNotificationService.publish_wallet_event(
        user_id=current_user.id,
        account_id=result.wallet.account_id,
        wallet_id=result.wallet.id,
        event_type="wallet.demo.reset",
        total_balance=result.wallet.current_balance,
        available_balance=result.wallet.available_balance,
        reserved_balance=result.wallet.reserved_balance,
        transaction_reference=result.transaction_reference,
        amount=result.reset_balance,
    )
    return result


@router.get("/transactions", response_model=WalletTransactionListResponse)
def list_wallet_transactions(
    account_id: int | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    scope: WalletFilterScope = Query(default="ALL"),
    tx_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    search: str | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: WalletService = Depends(get_wallet_service),
) -> WalletTransactionListResponse:
    """List paginated, filterable immutable DEMO wallet transactions."""
    return service.list_transactions(
        current_user,
        account_id=account_id,
        page=page,
        page_size=page_size,
        scope=scope,
        tx_type=tx_type,
        status=status,
        search=search,
        date_from=date_from,
        date_to=date_to,
    )


@router.get("/transactions/{transaction_id}", response_model=WalletTransactionOut)
def get_wallet_transaction_detail(
    transaction_id: int,
    current_user: User = Depends(get_current_user),
    service: WalletService = Depends(get_wallet_service),
) -> WalletTransactionOut:
    """Retrieve a single wallet transaction owned by the authenticated user."""
    return service.get_transaction_detail(current_user, transaction_id)


@router.get("/statements", response_model=StatementPreviewOut)
def get_wallet_statement_preview(
    account_id: int | None = Query(default=None),
    date_from: datetime | None = Query(default=None),
    date_to: datetime | None = Query(default=None),
    tx_type: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: WalletService = Depends(get_wallet_service),
) -> StatementPreviewOut:
    """Preview virtual DEMO account statement derived from the backend ledger."""
    return service.get_statement_preview(
        current_user,
        account_id=account_id,
        date_from=date_from,
        date_to=date_to,
        tx_type=tx_type,
    )


@router.post("/statements/export")
def export_wallet_statement(
    payload: StatementExportRequest,
    account_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: WalletService = Depends(get_wallet_service),
) -> Response:
    """Export virtual DEMO account statement as PDF or CSV."""
    preview = service.get_statement_preview(
        current_user,
        account_id=account_id,
        date_from=payload.date_from,
        date_to=payload.date_to,
        tx_type=payload.tx_type,
    )
    stamp = preview.generated_at.strftime("%Y%m%d_%H%M%S")
    if payload.format == "CSV":
        content = WalletStatementService.render_csv(preview)
        return Response(
            content=content,
            media_type="text/csv",
            headers={
                "Content-Disposition": f'attachment; filename="prime_evolves_demo_statement_{stamp}.csv"'
            },
        )

    pdf_bytes = WalletStatementService.render_pdf(preview)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="prime_evolves_demo_statement_{stamp}.pdf"'
        },
    )


@router.get("/analytics", response_model=WalletAnalyticsOut)
def get_wallet_analytics(
    range_key: AnalyticsRange = Query(default="30d", alias="range"),
    account_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: WalletService = Depends(get_wallet_service),
) -> WalletAnalyticsOut:
    """Compute virtual DEMO wallet analytics from actual ledger entries."""
    return service.get_analytics(
        current_user, range_key=range_key, account_id=account_id
    )


@router.get("/balance-history", response_model=list[BalanceHistoryPoint])
def get_wallet_balance_history(
    range_key: AnalyticsRange = Query(default="30d", alias="range"),
    account_id: int | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    service: WalletService = Depends(get_wallet_service),
) -> list[BalanceHistoryPoint]:
    """Return historical DEMO balance checkpoints from actual ledger entries."""
    return service.get_balance_history(
        current_user, range_key=range_key, account_id=account_id
    )


@router.post("/admin/adjust", response_model=WalletTransactionOut)
def admin_adjust_demo_wallet(
    payload: AdminWalletAdjustmentRequest,
    request: Request,
    admin_user: User = Depends(require_roles("ADMIN")),
    service: WalletService = Depends(get_wallet_service),
) -> WalletTransactionOut:
    """Audited administrative virtual DEMO balance adjustment."""
    return service.admin_adjust_demo_balance(
        admin_user,
        wallet_id=payload.wallet_id,
        amount=payload.amount,
        reason=payload.reason,
        ip_address=request.client.host if request.client else None,
    )


@router.post("/deposit")
def disabled_real_deposit(
    current_user: User = Depends(get_current_user),
) -> None:
    """Explicitly reject real-money deposits."""
    raise ForbiddenException(
        "Real-money deposits are disabled until regulatory authorization."
    )


@router.post("/withdraw")
def disabled_real_withdraw(
    current_user: User = Depends(get_current_user),
) -> None:
    """Explicitly reject real-money withdrawals."""
    raise ForbiddenException(
        "Real-money withdrawals are disabled until regulatory authorization."
    )
