import {
  Bell,
  ChevronDown,
  LogOut,
  Menu,
  Plus,
  Settings,
  UserCircle,
  Wallet,
  X,
} from "lucide-react";
import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AccountModeSelector } from "../../../components/accounts/AccountModeSelector";
import { BrandLogo, CamelMark } from "../../../components/common/BrandLogo";
import { StatusBadge } from "../../../components/common/StatusBadge";
import { ROUTES } from "../../../constants/routes";
import { authService } from "../../../services/authService";
import { useAuthStore } from "../../../stores/useAuthStore";
import type { Asset } from "../../../types/market";
import { useTerminalStore } from "../stores/useTerminalStore";
import type { MarketConnectionStatus } from "../types/terminal";

interface TerminalHeaderProps {
  selectedAsset?: Asset | null;
  connectionStatus?: MarketConnectionStatus;
  onOpenPairSelector?: () => void;
  hideAssetTabs?: boolean;
}

export function TerminalHeader({
  selectedAsset = null,
  onOpenPairSelector,
  hideAssetTabs = false,
}: TerminalHeaderProps) {
  const navigate = useNavigate();
  const { user, clearAuth } = useAuthStore();
  const setMobileAssetDrawerOpen = useTerminalStore(
    (s) => s.setMobileAssetDrawerOpen
  );
  const openAssetTabs = useTerminalStore((s) => s.openAssetTabs);
  const switchAssetTab = useTerminalStore((s) => s.switchAssetTab);
  const closeAssetTab = useTerminalStore((s) => s.closeAssetTab);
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
    <header className="sticky top-0 z-40 flex h-12 items-center justify-between gap-2 border-b border-[#292929] bg-[#0B0B0B]/95 px-3 backdrop-blur-md lg:px-4">
      {/* Left: Logo + Asset Tabs + Add Pair */}
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={() => setMobileAssetDrawerOpen(true)}
          aria-label="Open asset selector"
          className="rounded-lg border border-[#292929] p-1.5 text-zinc-300 hover:border-gold/50 hover:bg-[#151515] lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>

        <Link
          to={ROUTES.DASHBOARD}
          aria-label="PRIME EVOLVES Dashboard"
          className="inline-flex shrink-0 items-center sm:hidden"
        >
          <CamelMark className="h-7 w-7" />
        </Link>
        <div className="hidden shrink-0 sm:inline-flex">
          <BrandLogo to={ROUTES.DASHBOARD} />
        </div>
        {!hideAssetTabs && (
          <div
            role="tablist"
            aria-label="Open asset tabs"
            className="hidden max-w-[440px] items-center gap-1.5 overflow-x-auto py-0.5 lg:flex"
          >
            {openAssetTabs.map((tab) => {
              const isActive = selectedAsset?.id === tab.assetId;
              return (
                <div
                  key={`${tab.assetId}-${tab.marketType}`}
                  className={`inline-flex shrink-0 items-center gap-1.5 rounded-xl border px-2.5 py-1 text-xs transition-all duration-150 ${
                    isActive
                      ? "border-gold/55 bg-gold/15 text-white shadow-[0_0_14px_rgba(214,169,79,0.2)]"
                      : "border-[#292929] bg-[#151515] text-zinc-300 hover:border-gold/30 hover:text-white"
                  }`}
                >
                  <button
                    type="button"
                    role="tab"
                    aria-selected={isActive}
                    onClick={() => switchAssetTab(tab.assetId)}
                    className="inline-flex items-center gap-1.5"
                  >
                    <span className="font-mono font-bold">{tab.symbol}</span>{" "}
                    {tab.payoutPercentage && (
                      <span className="font-mono text-[11px] font-semibold text-champagne">
                        {Number(tab.payoutPercentage).toFixed(0)}%
                      </span>
                    )}{" "}
                    <StatusBadge
                      label={tab.marketType}
                      variant={tab.marketType === "LIVE" ? "success" : "warning"}
                    />
                  </button>
                  {openAssetTabs.length > 1 && (
                    <button
                      type="button"
                      aria-label={`Close ${tab.symbol} tab`}
                      onClick={() => closeAssetTab(tab.assetId)}
                      className="rounded p-0.5 text-zinc-400 hover:text-white"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  )}
                </div>
              );
            })}
            {onOpenPairSelector && (
              <button
                type="button"
                onClick={onOpenPairSelector}
                aria-label="Add asset tab"
                title="Add asset"
                className="inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-xl border border-[#292929] bg-[#151515] text-zinc-300 transition hover:border-gold/50 hover:text-champagne"
              >
                <Plus className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        )}
      </div>

      {/* Right: Account selector, Sandbox Deposit/Withdraw, Notifications, Profile */}
      <div className="flex shrink-0 items-center gap-2">
        <AccountModeSelector />

        <Link
          to={ROUTES.DEPOSIT}
          className="hidden items-center gap-1 whitespace-nowrap rounded-lg bg-[#0faf59] px-3 py-1.5 text-xs font-bold text-white transition hover:bg-[#13c667] sm:inline-flex"
        >
          <Plus className="h-3.5 w-3.5" />
          <span>Deposit</span>
        </Link>

        <Link
          to={ROUTES.WITHDRAW}
          className="hidden items-center whitespace-nowrap rounded-lg border border-[#292929] bg-[#151515] px-3 py-1.5 text-xs font-semibold text-zinc-200 transition hover:border-zinc-500 sm:inline-flex"
        >
          <span>Withdrawal</span>
        </Link>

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
