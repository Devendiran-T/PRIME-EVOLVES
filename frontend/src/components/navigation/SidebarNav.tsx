import {
  CandlestickChart,
  History,
  LayoutDashboard,
  LockKeyhole,
  Settings,
  ShieldCheck,
  UserCircle,
  Wallet,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { useAuthStore } from "../../stores/useAuthStore";

const USER_NAV_ITEMS = [
  { to: ROUTES.DASHBOARD, label: "Dashboard", icon: LayoutDashboard },
  { to: ROUTES.TERMINAL, label: "Trading Terminal", icon: CandlestickChart },
  { to: ROUTES.WALLET, label: "Wallet", icon: Wallet },
  { to: ROUTES.HISTORY, label: "Trade History", icon: History },
  { to: ROUTES.PROFILE, label: "Profile", icon: UserCircle },
  { to: ROUTES.SETTINGS, label: "Account Settings", icon: Settings },
  { to: ROUTES.SECURITY, label: "Security", icon: LockKeyhole },
];

export function SidebarNav() {
  const roles = useAuthStore((s) => s.user?.roles ?? []);
  const isAdmin = roles.includes("ADMIN") || roles.includes("SUPER_ADMIN");

  return (
    <nav aria-label="Main navigation" className="space-y-1 px-3 py-4">
      {USER_NAV_ITEMS.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
              isActive
                ? "bg-accent/15 text-accent ring-1 ring-accent/30"
                : "text-slate-400 hover:bg-elevated hover:text-slate-100"
            }`
          }
        >
          <Icon className="h-4 w-4 shrink-0" />
          <span>{label}</span>
        </NavLink>
      ))}
      {isAdmin && (
        <NavLink
          to={ROUTES.ADMIN}
          className={({ isActive }) =>
            `flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors ${
              isActive
                ? "bg-accent/15 text-accent ring-1 ring-accent/30"
                : "text-slate-400 hover:bg-elevated hover:text-slate-100"
            }`
          }
        >
          <ShieldCheck className="h-4 w-4 shrink-0" />
          <span>Admin Console</span>
        </NavLink>
      )}
    </nav>
  );
}
