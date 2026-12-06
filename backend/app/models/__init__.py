"""ORM models registry for Alembic discovery."""

from app.models.account import Account, AccountSettings
from app.models.auth import (
    EmailVerificationToken,
    PasswordResetToken,
    RefreshToken,
    UserPreference,
)
from app.models.base import Base
from app.models.chart_analysis import (
    UserChartDrawing,
    UserChartPreference,
    UserChartTemplate,
    UserIndicatorSetting,
)
from app.models.market import (
    Asset,
    AssetCategory,
    MarketCandle,
    MarketProvider,
    MarketQuote,
    MarketSession,
    ProviderAsset,
    ProviderStatusRecord,
    UserFavoriteAsset,
)
from app.models.system import AuditLog, SystemSetting
from app.models.trading import (
    DemoLedger,
    SettlementJob,
    Trade,
    TradeContractConfig,
    TradeEvent,
    TradePriceSnapshot,
)
from app.models.user import User, UserProfile, UserRole
from app.models.wallet import (
    DemoWallet,
    DemoWalletAdjustment,
    DemoWalletResetHistory,
    DemoWalletTransaction,
)

__all__ = [
    "Base",
    "User",
    "UserProfile",
    "UserRole",
    "UserPreference",
    "RefreshToken",
    "PasswordResetToken",
    "EmailVerificationToken",
    "Account",
    "AccountSettings",
    "AssetCategory",
    "MarketProvider",
    "Asset",
    "ProviderAsset",
    "MarketSession",
    "UserFavoriteAsset",
    "MarketQuote",
    "MarketCandle",
    "ProviderStatusRecord",
    "Trade",
    "TradePriceSnapshot",
    "TradeContractConfig",
    "TradeEvent",
    "DemoLedger",
    "SettlementJob",
    "UserChartPreference",
    "UserIndicatorSetting",
    "UserChartDrawing",
    "UserChartTemplate",
    "SystemSetting",
    "AuditLog",
    "DemoWallet",
    "DemoWalletTransaction",
    "DemoWalletAdjustment",
    "DemoWalletResetHistory",
]
