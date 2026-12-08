import { Bell, HelpCircle, Menu, PanelLeftClose, PanelLeftOpen, Wallet } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { useTerminalStore } from "../../features/terminal/stores/useTerminalStore";
import { useHealth } from "../../hooks/useHealth";
import { useAppStore } from "../../stores/useAppStore";
import { AccountModeSelector } from "../accounts/AccountModeSelector";
import { BrandLogo } from "../common/BrandLogo";
import { StatusBadge } from "../common/StatusBadge";
import { ProfileDropdown } from "./ProfileDropdown";

export function TopBar() {
  const {
    sidebarOpen,
    setSidebarOpen,
    sidebarCollapsed,
    setSidebarCollapsed,
  } = useAppStore();
  const { data: health, isError } = useHealth();
  const notifications = useTerminalStore((s) => s.notifications);
  const markAllNotificationsRead = useTerminalStore(
    (s) => s.markAllNotificationsRead
  );
  const unreadCount = notifications.filter((n) => !n.read).length;
  const [notifOpen, setNotifOpen] = useState(false);

  return (
    <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-borderSubtle bg-obsidianSecondary/95 px-3 backdrop-blur-md lg:px-5">
      <div className="flex items-center gap-2.5">
        <button
          type="button"
          onClick={() => setSidebarOpen(!sidebarOpen)}
          aria-label="Toggle navigation"
          className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary hover:border-gold/40 hover:bg-obsidianCard hover:text-white lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>

        <button
          type="button"
          onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
          aria-label={sidebarCollapsed ? "Expand sidebar" : "Collapse sidebar"}
          className="hidden rounded-lg border border-borderSubtle p-1.5 text-textSecondary hover:border-gold/40 hover:bg-obsidianCard hover:text-white lg:inline-flex"
        >
          {sidebarCollapsed ? (
            <PanelLeftOpen className="h-4 w-4" />
          ) : (
            <PanelLeftClose className="h-4 w-4" />
          )}
        </button>

        <div className="lg:hidden">
          <BrandLogo to={ROUTES.DASHBOARD} />
        </div>

        <nav
          aria-label="Header quick navigation"
          className="hidden items-center gap-1 md:flex"
        >
          <Link
            to={ROUTES.DASHBOARD}
            className="rounded-lg px-2.5 py-1.5 text-xs font-medium text-textSecondary transition hover:bg-obsidianCard hover:text-white"
          >
            Dashboard
          </Link>
          <Link
            to={ROUTES.TRADE}
            className="rounded-lg border border-gold/30 bg-gold/10 px-2.5 py-1 text-xs font-semibold text-champagne transition hover:bg-gold/20"
          >
            Trading Terminal
          </Link>
          <Link
            to={ROUTES.WALLET}
            className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-medium text-textSecondary transition hover:bg-obsidianCard hover:text-white"
          >
            <Wallet className="h-3.5 w-3.5 text-gold" />
            <span>Wallet</span>
          </Link>
        </nav>
      </div>

      <div className="flex items-center gap-2 sm:gap-2.5">
        <div className="hidden sm:block">
          <AccountModeSelector />
        </div>

        <div className="hidden md:block">
          <StatusBadge
            label={
              isError
                ? "API OFFLINE"
                : health
                ? `API ${health.status.toUpperCase()}`
                : "API CHECKING"
            }
            variant={
              isError
                ? "danger"
                : health?.status === "healthy"
                ? "success"
                : "warning"
            }
          />
        </div>

        <Link
          to={ROUTES.SUPPORT}
          aria-label="Help and support"
          className="hidden rounded-lg border border-borderSubtle p-1.5 text-textSecondary transition hover:border-gold/40 hover:bg-obsidianCard hover:text-white sm:inline-flex"
        >
          <HelpCircle className="h-4 w-4" />
        </Link>

        <div className="relative">
          <button
            type="button"
            aria-label="Notifications"
            onClick={() => setNotifOpen((v) => !v)}
            className="relative rounded-lg border border-borderSubtle p-1.5 text-textSecondary transition hover:border-gold/40 hover:bg-obsidianCard hover:text-white"
          >
            <Bell className="h-4 w-4" />
            {unreadCount > 0 && (
              <span className="absolute -right-1 -top-1 flex h-4 min-w-[16px] items-center justify-center rounded-full bg-gold px-1 text-[9px] font-bold text-black">
                {unreadCount}
              </span>
            )}
          </button>

          {notifOpen && (
            <div className="absolute right-0 z-50 mt-2 w-72 rounded-xl border border-gold/25 bg-obsidianPanel p-3 text-xs shadow-2xl">
              <div className="flex items-center justify-between border-b border-borderSubtle pb-2">
                <p className="font-semibold text-white">Notifications</p>
                <div className="flex items-center gap-2">
                  {unreadCount > 0 && (
                    <button
                      type="button"
                      onClick={markAllNotificationsRead}
                      className="text-[11px] font-medium text-champagne hover:text-gold"
                    >
                      Mark read
                    </button>
                  )}
                  <Link
                    to={ROUTES.NOTIFICATIONS}
                    onClick={() => setNotifOpen(false)}
                    className="text-[11px] font-medium text-textSecondary hover:text-white"
                  >
                    View all
                  </Link>
                </div>
              </div>
              {notifications.length === 0 ? (
                <p className="mt-2.5 text-textSecondary">
                  No new alerts. Platform notices and trade events appear here.
                </p>
              ) : (
                <div className="mt-2 max-h-56 space-y-2 overflow-y-auto">
                  {notifications.slice(0, 5).map((n) => (
                    <div
                      key={n.id}
                      className="rounded-lg border border-borderSubtle bg-obsidianCard p-2"
                    >
                      <p className="font-semibold text-white">{n.title}</p>
                      <p className="mt-0.5 text-[11px] text-textSecondary">
                        {n.message}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        <ProfileDropdown />
      </div>
    </header>
  );
}

export { TopBar as TopHeader };
