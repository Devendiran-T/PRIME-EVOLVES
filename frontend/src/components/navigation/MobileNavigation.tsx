import {
  CandlestickChart,
  LayoutDashboard,
  LineChart,
  Menu,
  Wallet,
} from "lucide-react";
import { NavLink } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { useAppStore } from "../../stores/useAppStore";

const MOBILE_TABS = [
  { to: ROUTES.DASHBOARD, label: "Dashboard", icon: LayoutDashboard },
  { to: ROUTES.TRADE, label: "Trade", icon: CandlestickChart },
  { to: ROUTES.MARKETS, label: "Markets", icon: LineChart },
  { to: ROUTES.WALLET, label: "Wallet", icon: Wallet },
];

export function MobileNavigation() {
  const { sidebarOpen, setSidebarOpen } = useAppStore();

  return (
    <nav
      aria-label="Mobile bottom navigation"
      className="fixed bottom-0 left-0 right-0 z-40 grid grid-cols-5 border-t border-borderSubtle bg-obsidianSecondary/95 backdrop-blur-md lg:hidden"
    >
      {MOBILE_TABS.map(({ to, label, icon: Icon }) => (
        <NavLink
          key={to}
          to={to}
          className={({ isActive }) =>
            `flex flex-col items-center justify-center gap-1 py-2 text-[10px] font-medium transition-colors ${
              isActive ? "text-champagne" : "text-textSecondary hover:text-white"
            }`
          }
        >
          <Icon className="h-4 w-4" />
          <span>{label}</span>
        </NavLink>
      ))}
      <button
        type="button"
        onClick={() => setSidebarOpen(!sidebarOpen)}
        className="flex flex-col items-center justify-center gap-1 py-2 text-[10px] font-medium text-textSecondary hover:text-white"
      >
        <Menu className="h-4 w-4" />
        <span>More</span>
      </button>
    </nav>
  );
}
