import {
  Activity,
  ArrowDownToLine,
  ArrowLeft,
  ArrowUpFromLine,
  FileSearch,
  HelpCircle,
  LayoutDashboard,
  Menu,
  ReceiptText,
  Settings,
  Shield,
  SlidersHorizontal,
  UserCheck,
  Users,
  X,
} from "lucide-react";
import { useState } from "react";
import { Link, NavLink, Outlet, useLocation } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { PageTransition } from "../animations/PageTransition";
import { BrandLogo } from "../common/BrandLogo";
import { StatusBadge } from "../common/StatusBadge";
import { ProfileDropdown } from "../navigation/ProfileDropdown";

const ADMIN_NAV_ITEMS = [
  { to: ROUTES.ADMIN, label: "Overview", icon: LayoutDashboard, end: true },
  { to: ROUTES.ADMIN_USERS, label: "User Management", icon: Users },
  { to: ROUTES.ADMIN_VERIFICATION, label: "KYC Verification", icon: UserCheck },
  { to: ROUTES.ADMIN_DEPOSITS, label: "Deposit Management", icon: ArrowDownToLine },
  { to: ROUTES.ADMIN_WITHDRAWALS, label: "Withdrawal Management", icon: ArrowUpFromLine },
  { to: ROUTES.ADMIN_TRANSACTIONS, label: "Transaction Management", icon: ReceiptText },
  { to: ROUTES.ADMIN_TRADING, label: "Trading Configuration", icon: SlidersHorizontal },
  { to: ROUTES.ADMIN_NOTIFICATIONS, label: "Notifications", icon: Activity },
  { to: ROUTES.ADMIN_SUPPORT, label: "Support Tickets", icon: HelpCircle },
  { to: ROUTES.ADMIN_SETTINGS, label: "Platform Settings", icon: Settings },
  { to: ROUTES.ADMIN_ROLES, label: "Roles and Permissions", icon: Shield },
  { to: ROUTES.ADMIN_AUDIT_LOGS, label: "Audit Logs", icon: FileSearch },
];

export function AdminShell() {
  const [mobileOpen, setMobileOpen] = useState(false);
  const { pathname } = useLocation();

  const navContent = (
    <nav aria-label="Admin navigation" className="space-y-1 px-3 py-4">
      {ADMIN_NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
        <NavLink
          key={to}
          to={to}
          end={end}
          onClick={() => setMobileOpen(false)}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-xl px-3 py-2 text-xs font-medium transition-colors ${
              isActive
                ? "border border-gold/35 bg-gold/15 text-champagne"
                : "border border-transparent text-textSecondary hover:bg-obsidianCard hover:text-white"
            }`
          }
        >
          <Icon className="h-4 w-4 shrink-0" />
          <span className="truncate">{label}</span>
        </NavLink>
      ))}
    </nav>
  );

  return (
    <div className="flex min-h-screen bg-obsidian text-white">
      <aside className="hidden w-64 shrink-0 border-r border-borderSubtle bg-obsidianSecondary lg:flex lg:flex-col">
        <div className="flex h-14 items-center justify-between border-b border-borderSubtle px-4">
          <BrandLogo to={ROUTES.ADMIN} />
        </div>
        <div className="flex-1 overflow-y-auto">{navContent}</div>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/70 backdrop-blur-sm"
            onClick={() => setMobileOpen(false)}
            aria-hidden="true"
          />
          <aside className="relative z-10 flex w-72 flex-col border-r border-borderSubtle bg-obsidianSecondary">
            <div className="flex h-14 items-center justify-between border-b border-borderSubtle px-4">
              <BrandLogo to={ROUTES.ADMIN} />
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close admin navigation"
                className="rounded-lg p-1.5 text-textSecondary hover:bg-obsidianCard hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="flex-1 overflow-y-auto">{navContent}</div>
          </aside>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-14 items-center justify-between border-b border-borderSubtle bg-obsidianSecondary/95 px-4 backdrop-blur-md lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open admin navigation"
              className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary hover:bg-obsidianCard hover:text-white lg:hidden"
            >
              <Menu className="h-4 w-4" />
            </button>
            <StatusBadge label="ADMIN OPERATIONS" variant="gold" />
          </div>

          <div className="flex items-center gap-3">
            <Link
              to={ROUTES.DASHBOARD}
              className="inline-flex items-center gap-1.5 rounded-lg border border-borderSubtle bg-obsidianPanel px-3 py-1.5 text-xs font-medium text-zinc-200 transition hover:border-gold/40 hover:bg-obsidianCard"
            >
              <ArrowLeft className="h-3.5 w-3.5 text-gold" />
              <span>Back to User App</span>
            </Link>
            <ProfileDropdown />
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 lg:p-6">
          <PageTransition routeKey={pathname}>
            <Outlet />
          </PageTransition>
        </main>
      </div>
    </div>
  );
}

export { AdminShell as AdminLayout };
