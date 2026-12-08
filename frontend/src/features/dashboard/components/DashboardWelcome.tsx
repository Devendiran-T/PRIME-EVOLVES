import { Bell, Calendar, UserCircle } from "lucide-react";
import { Link } from "react-router-dom";
import { StatusBadge } from "../../../components/common/StatusBadge";
import { ROUTES } from "../../../constants/routes";
import type { AuthUser } from "../../../types/auth";

interface DashboardWelcomeProps {
  user: AuthUser | null;
  firstName: string;
  accountNumber: string | null;
  unreadNotifications: number;
}

export function DashboardWelcome({
  user,
  firstName,
  accountNumber,
  unreadNotifications,
}: DashboardWelcomeProps) {
  const todayLabel = new Date().toLocaleDateString(undefined, {
    weekday: "short",
    month: "short",
    day: "numeric",
    year: "numeric",
  });

  return (
    <div className="flex flex-col justify-between gap-4 rounded-2xl border border-gold/25 bg-gradient-to-r from-obsidianCard via-obsidianPanel to-obsidianSecondary p-5 sm:flex-row sm:items-center">
      <div>
        <div className="flex flex-wrap items-center gap-2.5">
          <h1 className="text-xl font-bold tracking-tight text-white sm:text-2xl">
            Welcome back, {firstName}
          </h1>
          {user && (
            <StatusBadge
              label={user.status}
              variant={user.status === "ACTIVE" ? "success" : "warning"}
            />
          )}
        </div>
        <p className="mt-1 text-xs text-textSecondary sm:text-sm">
          Your trading activity and account overview.
        </p>
        <div className="mt-2.5 flex flex-wrap items-center gap-3 text-[11px] text-textSecondary">
          <span className="font-mono text-champagne">
            Account ID: #{user?.id ?? "—"}
            {accountNumber ? ` · ${accountNumber}` : ""}
          </span>
          <span className="inline-flex items-center gap-1">
            <Calendar className="h-3.5 w-3.5 text-gold" />
            {todayLabel}
          </span>
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2">
        <Link
          to={ROUTES.NOTIFICATIONS}
          className="relative inline-flex items-center gap-1.5 rounded-xl border border-borderSubtle bg-obsidian px-3 py-2 text-xs font-medium text-white transition hover:border-gold/45"
        >
          <Bell className="h-3.5 w-3.5 text-gold" />
          <span>Notifications</span>
          {unreadNotifications > 0 && (
            <span className="rounded-full bg-gold px-1.5 py-0.5 font-mono text-[10px] font-bold text-black">
              {unreadNotifications}
            </span>
          )}
        </Link>
        <Link
          to={ROUTES.PROFILE}
          className="inline-flex items-center gap-1.5 rounded-xl border border-gold/35 bg-gold/10 px-3 py-2 text-xs font-semibold text-champagne transition hover:bg-gold/20"
        >
          <UserCircle className="h-3.5 w-3.5" />
          <span>Profile</span>
        </Link>
      </div>
    </div>
  );
}
