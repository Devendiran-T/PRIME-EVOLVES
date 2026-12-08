"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    accounts,
    admin,
    auth,
    chart_analysis,
    dashboard,
    demo,
    health,
    kyc,
    live_integration,
    market_data,
    markets,
    notifications,
    profile,
    providers,
    trades,
    users,
    wallet,
    wallets,
)
from app.modules.admin.router import admin_ops_router
from app.modules.compliance.router import (
    admin_compliance_router,
    compliance_router,
    privacy_router,
)
from app.modules.deposits.router import deposits_router, payments_router
from app.modules.history.router import history_router
from app.modules.promotions.router import promotions_router, referrals_router
from app.modules.support.router import support_router
from app.modules.withdrawals.router import payouts_router, withdrawals_router

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(profile.router)
api_v1_router.include_router(kyc.router)
api_v1_router.include_router(notifications.router)
api_v1_router.include_router(dashboard.router)
api_v1_router.include_router(markets.router)
api_v1_router.include_router(market_data.router)
api_v1_router.include_router(providers.router)
api_v1_router.include_router(live_integration.instruments_router)
api_v1_router.include_router(live_integration.live_router)
api_v1_router.include_router(live_integration.paper_router)
api_v1_router.include_router(live_integration.execution_router)
api_v1_router.include_router(accounts.router)
api_v1_router.include_router(trades.router)
api_v1_router.include_router(trades.trading_router)
api_v1_router.include_router(demo.router)
api_v1_router.include_router(chart_analysis.indicators_router)
api_v1_router.include_router(chart_analysis.chart_router)
api_v1_router.include_router(wallet.router)
api_v1_router.include_router(wallets.router)
api_v1_router.include_router(deposits_router)
api_v1_router.include_router(payments_router)
api_v1_router.include_router(withdrawals_router)
api_v1_router.include_router(payouts_router)
api_v1_router.include_router(promotions_router)
api_v1_router.include_router(referrals_router)
api_v1_router.include_router(history_router)
api_v1_router.include_router(support_router)
api_v1_router.include_router(admin.router)
api_v1_router.include_router(admin_ops_router)
api_v1_router.include_router(compliance_router)
api_v1_router.include_router(admin_compliance_router)
api_v1_router.include_router(privacy_router)
