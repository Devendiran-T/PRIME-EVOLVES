import {
  BarChart2,
  CandlestickChart,
  HelpCircle,
  LayoutDashboard,
  UserCircle,
  Wallet,
} from "lucide-react";
import { Link, useLocation } from "react-router-dom";
import { ROUTES } from "../../../constants/routes";

interface RailItem {
  label: string;
  to: string;
  icon: typeof CandlestickChart;
  match: (path: string) => boolean;
}

const RAIL_ITEMS: RailItem[] = [
  {
    label: "TRADE",
    to: ROUTES.TERMINAL,
    icon: CandlestickChart,
    match: (p) => p.includes("/terminal"),
  },
  {
    label: "WALLET",
    to: ROUTES.WALLET_DASHBOARD,
    icon: Wallet,
    match: (p) => p.includes("/wallet"),
  },
  {
    label: "ACCOUNT",
    to: ROUTES.PROFILE,
    icon: UserCircle,
    match: (p) => p.includes("/profile"),
  },
  {
    label: "HISTORY",
    to: ROUTES.HISTORY,
    icon: BarChart2,
    match: (p) => p.includes("/history"),
  },
  {
    label: "DASHBOARD",
    to: ROUTES.DASHBOARD,
    icon: LayoutDashboard,
    match: (p) => p.includes("/dashboard") && !p.includes("/wallet"),
  },
  {
    label: "SUPPORT",
    to: ROUTES.SETTINGS,
    icon: HelpCircle,
    match: (p) => p.includes("/settings"),
  },
];

export function TerminalIconRail() {
  const { pathname } = useLocation();

  return (
    <aside
      aria-label="Terminal quick navigation"
      className="hidden w-16 shrink-0 flex-col items-center justify-between border-r border-[#292929] bg-[#0B0B0B] py-3 lg:flex"
    >
      <div className="flex w-full flex-col items-center gap-1.5 px-1.5">
        {RAIL_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = item.match(pathname);
          return (
            <Link
              key={item.label}
              to={item.to}
              className={`flex w-full flex-col items-center gap-1 rounded-xl py-2.5 text-[9px] font-bold tracking-wider transition-all ${
                active
                  ? "border border-gold/40 bg-gold/15 text-champagne shadow-[0_0_16px_rgba(214,169,79,0.18)]"
                  : "text-[#A3A3A3] hover:bg-[#151515] hover:text-white"
              }`}
            >
              <Icon className="h-4 w-4" />
              <span>{item.label}</span>
            </Link>
          );
        })}
      </div>

      <div className="px-2 text-center">
        <span className="block rounded border border-gold/30 bg-gold/10 px-1.5 py-0.5 text-[8px] font-bold tracking-widest text-champagne">
          DEMO
        </span>
      </div>
    </aside>
  );
}
