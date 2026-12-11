"""Quotex connection, authentication, demo-account enforcement, and recovery manager."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path
from typing import Any

from curl_cffi.requests import Response as CurlResponse
from pyquotex.qxtypes import ReconnectPolicy
from pyquotex.stable_api import Quotex

if not hasattr(CurlResponse, "reason_phrase"):
    CurlResponse.reason_phrase = property(  # type: ignore[attr-defined]
        lambda self: getattr(self, "reason", "") or f"HTTP {self.status_code}"
    )

from app.core.config import get_settings
from app.core.logging import get_logger
from app.integrations.market_data.base_provider import is_placeholder_secret

logger = get_logger(__name__)


class QuotexConnectionManager:
    """Manages a single authenticated PyQuotex client lifecycle in PRACTICE (DEMO) mode."""

    def __init__(self) -> None:
        self._client: Quotex | None = None
        self._lock = asyncio.Lock()
        self._connected = False
        self._authenticated = False
        self._last_connected_at: datetime | None = None
        self._last_error: str | None = None
        self._reconnect_count = 0

    @property
    def is_configured(self) -> bool:
        settings = get_settings()
        return (
            settings.quotex_enabled
            and not is_placeholder_secret(settings.quotex_email)
            and not is_placeholder_secret(settings.quotex_password)
        )

    @property
    def is_connected(self) -> bool:
        return self._connected and self._client is not None

    @property
    def is_authenticated(self) -> bool:
        return self._authenticated and self._client is not None

    @property
    def last_connected_at(self) -> datetime | None:
        return self._last_connected_at

    @property
    def last_error(self) -> str | None:
        return self._last_error

    @property
    def reconnect_count(self) -> int:
        return self._reconnect_count

    def _build_client(self) -> Quotex:
        settings = get_settings()
        session_dir = Path(settings.quotex_session_dir)
        session_dir.mkdir(parents=True, exist_ok=True)
        client = Quotex(
            email=settings.quotex_email,
            password=settings.quotex_password,
            host=settings.quotex_host or None,
            lang=settings.quotex_lang or "en",
            root_path=str(session_dir),
            reconnect_policy=ReconnectPolicy(enabled=True),
        )
        if settings.quotex_ssid.strip():
            client.set_session(
                user_agent=settings.quotex_user_agent.strip()
                or "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
                cookies=settings.quotex_cookies.strip() or None,
                ssid=settings.quotex_ssid.strip(),
            )
        # Safety: always enforce DEMO / PRACTICE mode unless all production gates are active
        client.set_account_mode("PRACTICE")
        return client

    async def connect(self) -> bool:
        """Connect and authenticate in PRACTICE (DEMO) mode."""
        if not self.is_configured:
            self._connected = False
            self._authenticated = False
            self._last_error = "Quotex integration is disabled or credentials are not configured."
            return False

        async with self._lock:
            if self._client is not None and await self.check_connected_unlocked():
                return True

            try:
                if self._client is None:
                    self._client = self._build_client()
                else:
                    self._client.set_account_mode("PRACTICE")

                try:
                    import pyquotex.network.login as pq_login  # type: ignore[import-untyped]

                    def _blocked_pin_input(prompt: str = "") -> str:
                        raise RuntimeError(
                            f"Quotex PIN verification required ({prompt.strip()}); update QUOTEX_SSID/QUOTEX_COOKIES."
                        )

                    pq_login.input = _blocked_pin_input  # type: ignore[attr-defined]
                except Exception:  # noqa: BLE001
                    pass

                try:
                    ok, reason = await asyncio.wait_for(self._client.connect(), timeout=15.0)
                except asyncio.TimeoutError:
                    try:
                        await self._client.close()
                    except Exception:  # noqa: BLE001
                        pass
                    self._client = None
                    raise RuntimeError("Quotex connection timed out after 15s.")
                if not ok:
                    self._connected = False
                    self._authenticated = False
                    self._last_error = str(reason or "Quotex connection failed.")
                    logger.warning("Quotex connect failed: %s", self._last_error)
                    return False

                # Explicitly verify PRACTICE/DEMO mode
                self._client.set_account_mode("PRACTICE")
                self._connected = True
                self._authenticated = True
                self._last_connected_at = datetime.now(timezone.utc)
                self._last_error = None
                logger.info("Quotex connected and authenticated in PRACTICE (DEMO) mode.")
                return True
            except Exception as exc:  # noqa: BLE001
                self._connected = False
                self._authenticated = False
                self._last_error = str(exc)
                logger.error("Quotex connect error: %s", exc)
                return False

    async def check_connected_unlocked(self) -> bool:
        if self._client is None:
            return False
        try:
            ok = bool(await self._client.check_connect())
            self._connected = ok
            return ok
        except Exception as exc:  # noqa: BLE001
            self._connected = False
            self._last_error = str(exc)
            return False

    async def check_health(self) -> bool:
        """Verify live WebSocket connectivity, attempting recovery if disconnected."""
        if not self.is_configured:
            return False
        if self._client is not None and await self.check_connected_unlocked():
            return True
        return await self.recover_connection()

    async def recover_connection(self) -> bool:
        """Attempt to recover a dropped Quotex connection."""
        if not self.is_configured:
            return False
        self._reconnect_count += 1
        logger.info("Attempting Quotex connection recovery (attempt #%d)", self._reconnect_count)
        await self.disconnect()
        return await self.connect()

    async def disconnect(self) -> None:
        """Close the PyQuotex client cleanly."""
        async with self._lock:
            if self._client is not None:
                try:
                    await self._client.close()
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Error closing Quotex client: %s", exc)
                finally:
                    self._client = None
            self._connected = False
            self._authenticated = False

    async def get_client(self) -> Quotex | None:
        """Return an active connected Quotex client, connecting or recovering if needed."""
        if not self.is_configured:
            return None
        if self._client is None or not await self.check_connected_unlocked():
            ok = await self.connect()
            if not ok:
                return None
        return self._client

    async def get_demo_balance(self) -> Decimal | None:
        """Fetch PRACTICE (DEMO) balance from Quotex without altering local wallet balances."""
        client = await self.get_client()
        if client is None:
            return None
        settings = get_settings()
        try:
            client.set_account_mode("PRACTICE")
            raw_balance = await client.get_balance(timeout=settings.quotex_timeout_seconds)
            return Decimal(str(raw_balance))
        except Exception as exc:  # noqa: BLE001
            self._last_error = str(exc)
            logger.warning("Quotex get_balance failed: %s", exc)
            return None

    def get_status_summary(self) -> dict[str, Any]:
        """Return non-sensitive connection status (never exposes credentials or cookies)."""
        settings = get_settings()
        return {
            "enabled": settings.quotex_enabled,
            "configured": self.is_configured,
            "connected": self._connected,
            "authenticated": self._authenticated,
            "account_mode": "PRACTICE",
            "otc_enabled": settings.quotex_otc_enabled,
            "last_connected_at": (
                self._last_connected_at.isoformat() if self._last_connected_at else None
            ),
            "reconnect_count": self._reconnect_count,
            "last_error": self._last_error,
        }


_quotex_manager: QuotexConnectionManager | None = None


def get_quotex_connection_manager() -> QuotexConnectionManager:
    """Return singleton QuotexConnectionManager."""
    global _quotex_manager
    if _quotex_manager is None:
        _quotex_manager = QuotexConnectionManager()
    return _quotex_manager
