import {
  ArrowDownToLine,
  ArrowUpFromLine,
  CandlestickChart,
  Gift,
  HelpCircle,
  History,
  LayoutDashboard,
  LineChart,
  Radar,
  ReceiptText,
  Settings,
  ShieldCheck,
  Star,
  UserCheck,
  Wallet,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { useAuthStore } from "../../stores/useAuthStore";

const USER_NAV_ITEMS = [
  { to: ROUTES.DASHBOARD, label: "Dashboard", icon: LayoutDashboard },
  { to: ROUTES.TRADE, label: "Trade", icon: CandlestickChart },
  { to: ROUTES.MARKETS, label: "Markets", icon: LineChart },
  { to: ROUTES.SCANNER, label: "AI Scanner", icon: Radar },
  { to: ROUTES.WATCHLIST, label: "Watchlist", icon: Star },
  { to: ROUTES.HISTORY, label: "Trading History", icon: History },
  { to: ROUTES.WALLET, label: "Wallet", icon: Wallet },
  { to: ROUTES.DEPOSIT, label: "Deposit", icon: ArrowDownToLine },
  { to: ROUTES.WITHDRAW, label: "Withdraw", icon: ArrowUpFromLine },
  { to: ROUTES.TRANSACTIONS, label: "Transactions", icon: ReceiptText },
  { to: ROUTES.BONUSES, label: "Bonuses", icon: Gift },
  { to: ROUTES.VERIFICATION, label: "Verification", icon: UserCheck },
  { to: ROUTES.SUPPORT, label: "Support", icon: HelpCircle },
  { to: ROUTES.SETTINGS, label: "Settings", icon: Settings },
];

interface SidebarNavProps {
  collapsed?: boolean;
  onNavigate?: () => void;
}

export function SidebarNav({ collapsed = false, onNavigate }: SidebarNavProps) {
  const roles = useAuthStore((s) => s.user?.roles ?? []);
  const isAdmin = roles.includes("ADMIN") || roles.includes("SUPER_ADMIN");

  return (
    <nav aria-label="Main navigation" className="space-y-1 px-2.5 py-4">
      {USER_NAV_ITEMS.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          onClick={onNavigate}
          title={collapsed ? label : undefined}
          className={({ isActive }) =>
            `group relative flex items-center gap-3 rounded-xl px-3 py-2 text-xs font-medium transition-all duration-200 ${
              collapsed ? "justify-center px-2" : ""
            } ${
              isActive
                ? "border border-gold/40 bg-gradient-to-r from-gold/20 via-gold/10 to-transparent text-champagne shadow-[0_0_18px_rgba(214,169,79,0.16)]"
                : "border border-transparent text-textSecondary hover:translate-x-0.5 hover:bg-obsidianCard hover:text-white"
            }`
          }
        >
          {({ isActive }) => (
            <>
              {isActive && !collapsed && (
                <span
                  aria-hidden="true"
                  className="absolute left-0 top-1.5 bottom-1.5 w-[3px] rounded-r-full bg-gradient-to-b from-champagne to-gold"
                />
              )}
              <Icon className="h-4 w-4 shrink-0 transition-transform duration-150 group-hover:scale-105" />
              {!collapsed && <span className="truncate">{label}</span>}
            </>
          )}
        </NavLink>
      ))}
      {isAdmin && (
        <div className="pt-2">
          <div className="mb-2 border-t border-borderSubtle" />
          <NavLink
            to={ROUTES.ADMIN}
            onClick={onNavigate}
            title={collapsed ? "Admin Console" : undefined}
            className={({ isActive }) =>
              `group flex items-center gap-3 rounded-xl px-3 py-2 text-xs font-medium transition-all duration-150 ${
                collapsed ? "justify-center px-2" : ""
              } ${
                isActive
                  ? "border border-gold/35 bg-gold/15 text-champagne"
                  : "border border-transparent text-textSecondary hover:bg-obsidianCard hover:text-white"
              }`
            }
          >
            <ShieldCheck className="h-4 w-4 shrink-0 text-gold" />
            {!collapsed && <span className="truncate">Admin Console</span>}
          </NavLink>
        </div>
      )}
    </nav>
  );
}

export { SidebarNav as Sidebar };
