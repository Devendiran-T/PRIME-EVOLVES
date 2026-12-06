"""API v1 router aggregation."""

from fastapi import APIRouter

from app.api.v1.endpoints import (
    accounts,
    admin,
    auth,
    chart_analysis,
    health,
    markets,
    providers,
    trades,
    users,
    wallet,
)

api_v1_router = APIRouter()
api_v1_router.include_router(health.router)
api_v1_router.include_router(auth.router)
api_v1_router.include_router(users.router)
api_v1_router.include_router(markets.router)
api_v1_router.include_router(providers.router)
api_v1_router.include_router(accounts.router)
api_v1_router.include_router(trades.router)
api_v1_router.include_router(trades.trading_router)
api_v1_router.include_router(chart_analysis.indicators_router)
api_v1_router.include_router(chart_analysis.chart_router)
api_v1_router.include_router(wallet.router)
api_v1_router.include_router(admin.router)
