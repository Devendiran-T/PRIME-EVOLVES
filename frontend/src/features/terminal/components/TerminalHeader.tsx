import {
  Bell,
  ChevronDown,
  LayoutDashboard,
  Lock,
  LogOut,
  Menu,
  Plus,
  Settings,
  UserCircle,
  Wallet,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AccountModeSelector } from "../../../components/accounts/AccountModeSelector";
import { BrandLogo } from "../../../components/common/BrandLogo";
import { StatusBadge } from "../../../components/common/StatusBadge";
import { ROUTES } from "../../../constants/routes";
import { authService } from "../../../services/authService";
import { useAuthStore } from "../../../stores/useAuthStore";
import type { Asset } from "../../../types/market";
import { useTerminalStore } from "../stores/useTerminalStore";
import type { MarketConnectionStatus } from "../types/terminal";
import { MarketStatus } from "./MarketStatus";

interface TerminalHeaderProps {
  selectedAsset: Asset | null;
  connectionStatus: MarketConnectionStatus;
  onOpenPairSelector?: () => void;
}

export function TerminalHeader({
  selectedAsset,
  connectionStatus,
  onOpenPairSelector,
}: TerminalHeaderProps) {
  const navigate = useNavigate();
  const { user, clearAuth } = useAuthStore();
  const setMobileAssetDrawerOpen = useTerminalStore(
    (s) => s.setMobileAssetDrawerOpen
  );
  const notifications = useTerminalStore((s) => s.notifications);
  const markAllNotificationsRead = useTerminalStore(
    (s) => s.markAllNotificationsRead
  );
  const unreadCount = notifications.filter((n) => !n.read).length;
  const [profileMenuOpen, setProfileMenuOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);

  const handleLogout = async () => {
    try {
      await authService.logout();
    } finally {
      clearAuth();
      navigate(ROUTES.LOGIN);
    }
  };

  return (
    <header className="sticky top-0 z-40 flex h-14 items-center justify-between border-b border-[#292929] bg-[#0B0B0B]/95 px-3 backdrop-blur-md lg:px-5">
      {/* Left: Logo + Nav */}
      <div className="flex items-center gap-4">
        <button
          type="button"
          onClick={() => setMobileAssetDrawerOpen(true)}
          aria-label="Open asset selector"
          className="rounded-lg border border-[#292929] p-1.5 text-zinc-300 hover:border-gold/50 hover:bg-[#151515] lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>

        <BrandLogo to={ROUTES.LANDING} />

        <nav
          aria-label="Terminal navigation"
          className="hidden items-center gap-1.5 md:flex"
        >
          <Link
            to={ROUTES.DASHBOARD}
            className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 text-xs font-medium text-[#A3A3A3] transition-colors hover:bg-[#151515] hover:text-white"
          >
            <LayoutDashboard className="h-3.5 w-3.5" />
            <span>Dashboard</span>
          </Link>
          <span className="inline-flex items-center rounded-lg border border-gold/30 bg-gold/10 px-2.5 py-1 text-xs font-semibold text-champagne">
            Trading Terminal
          </span>
        </nav>
      </div>

      {/* Center: Selected Asset Pair Pill & Connection Status */}
      <div className="hidden items-center gap-2.5 xl:flex">
        {onOpenPairSelector && (
          <div className="flex items-center gap-1.5">
            <button
              type="button"
              onClick={onOpenPairSelector}
              className="inline-flex items-center gap-2 rounded-xl border border-[#292929] bg-[#151515] px-3 py-1.5 text-xs transition hover:border-gold/50"
            >
              <span className="font-mono font-bold text-white">
                {selectedAsset ? selectedAsset.symbol : "Select Pair"}
              </span>
              {selectedAsset?.payout_percentage && (
                <span className="font-mono font-semibold text-champagne">
                  {Number(selectedAsset.payout_percentage).toFixed(0)}%
                </span>
              )}
              {selectedAsset && (
                <StatusBadge
                  label={selectedAsset.market_type}
                  variant={
                    selectedAsset.market_type === "LIVE" ? "success" : "warning"
                  }
                />
              )}
              <ChevronDown className="h-3.5 w-3.5 text-[#A3A3A3]" />
            </button>
            <button
              type="button"
              onClick={onOpenPairSelector}
              aria-label="Add trade pair"
              className="flex h-8 w-8 items-center justify-center rounded-xl border border-[#292929] bg-[#151515] text-champagne transition hover:border-gold/50 hover:bg-gold/10"
            >
              <Plus className="h-4 w-4" />
            </button>
          </div>
        )}
        <MarketStatus status={connectionStatus} />
      </div>

      {/* Right: Account selector, Disabled Deposit, Notifications, Profile */}
      <div className="flex items-center gap-2 sm:gap-3">
        <AccountModeSelector />

        <button
          type="button"
          disabled
          title="Deposits are disabled until real-money authorization."
          className="hidden cursor-not-allowed items-center gap-1.5 rounded-md border border-borderSubtle bg-canvas px-3 py-1.5 text-xs font-semibold text-slate-500 sm:inline-flex"
        >
          <Lock className="h-3 w-3" />
          <span>Deposit</span>
        </button>

        {/* Notifications */}
        <div className="relative">
          <button
            type="button"
            aria-label="Notifications"
            onClick={() => {
              setNotifOpen((v) => !v);
              setProfileMenuOpen(false);
            }}
            className="relative rounded-lg border border-[#292929] p-1.5 text-zinc-400 hover:border-gold/50 hover:bg-[#151515] hover:text-white"
          >
            <Bell className="h-4 w-4" />
            {unreadCount > 0 && (
              <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-gold px-1 text-[9px] font-bold text-black">
                {unreadCount}
              </span>
            )}
          </button>
          {notifOpen && (
            <div className="absolute right-0 mt-2 w-72 rounded-xl border border-[#292929] bg-[#101010] p-3 text-xs shadow-2xl">
              <div className="flex items-center justify-between border-b border-[#292929] pb-2">
                <p className="font-semibold text-white">Notifications</p>
                {unreadCount > 0 && (
                  <button
                    type="button"
                    onClick={markAllNotificationsRead}
                    className="text-[11px] font-medium text-champagne hover:text-gold"
                  >
                    Mark all read
                  </button>
                )}
              </div>
              {notifications.length === 0 ? (
                <p className="mt-2.5 text-[#A3A3A3]">
                  No new terminal alerts. Market feeds and trade events are monitored automatically.
                </p>
              ) : (
                <div className="mt-2 max-h-60 space-y-2 overflow-y-auto">
                  {notifications.map((n) => (
                    <div
                      key={n.id}
                      className={`rounded-lg border p-2 ${
                        n.read
                          ? "border-[#292929] bg-[#0B0B0B]"
                          : "border-gold/30 bg-gold/5"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-white">{n.title}</span>
                        <span className="font-mono text-[10px] text-[#A3A3A3]">
                          {new Date(n.timestamp).toLocaleTimeString()}
                        </span>
                      </div>
                      <p className="mt-0.5 text-[11px] text-zinc-300">{n.message}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Settings shortcut */}
        <Link
          to={ROUTES.SETTINGS}
          aria-label="Account settings"
          className="hidden rounded-md border border-borderSubtle p-1.5 text-slate-400 hover:bg-elevated hover:text-white sm:inline-flex"
        >
          <Settings className="h-4 w-4" />
        </Link>

        {/* Profile Dropdown */}
        <div className="relative">
          <button
            type="button"
            aria-label="User profile menu"
            onClick={() => {
              setProfileMenuOpen((v) => !v);
              setNotifOpen(false);
            }}
            className="inline-flex items-center gap-1.5 rounded-md border border-borderSubtle bg-canvas px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:bg-elevated"
          >
            <UserCircle className="h-4 w-4 text-accent" />
            <span className="hidden max-w-[100px] truncate md:inline">
              {user?.full_name ?? "Trader"}
            </span>
            <ChevronDown className="h-3.5 w-3.5 text-slate-400" />
          </button>

          {profileMenuOpen && (
            <div className="absolute right-0 mt-2 w-48 rounded-lg border border-borderSubtle bg-surface py-1.5 text-xs shadow-xl">
              <Link
                to={ROUTES.PROFILE}
                onClick={() => setProfileMenuOpen(false)}
                className="flex items-center gap-2 px-3 py-2 text-slate-300 hover:bg-elevated hover:text-white"
              >
                <UserCircle className="h-3.5 w-3.5" />
                <span>Profile</span>
              </Link>
              <Link
                to={ROUTES.SETTINGS}
                onClick={() => setProfileMenuOpen(false)}
                className="flex items-center gap-2 px-3 py-2 text-slate-300 hover:bg-elevated hover:text-white"
              >
                <Settings className="h-3.5 w-3.5" />
                <span>Account Settings</span>
              </Link>
              <Link
                to={ROUTES.WALLET}
                onClick={() => setProfileMenuOpen(false)}
                className="flex items-center gap-2 px-3 py-2 text-slate-300 hover:bg-elevated hover:text-white"
              >
                <Wallet className="h-3.5 w-3.5" />
                <span>Wallet</span>
              </Link>
              <div className="my-1 border-t border-borderSubtle" />
              <button
                type="button"
                onClick={handleLogout}
                className="flex w-full items-center gap-2 px-3 py-2 text-left text-rose-400 hover:bg-elevated"
              >
                <LogOut className="h-3.5 w-3.5" />
                <span>Logout</span>
              </button>
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
