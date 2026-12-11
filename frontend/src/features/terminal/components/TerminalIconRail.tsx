import {
  BarChart2,
  CandlestickChart,
  ChevronLeft,
  ChevronRight,
  HelpCircle,
  LayoutDashboard,
  Radar,
  Settings,
  UserCircle,
  Wallet,
} from "lucide-react";
import { useState } from "react";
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
    label: "SCANNER",
    to: ROUTES.SCANNER,
    icon: Radar,
    match: (p) => p.includes("/scanner"),
  },
  {
    label: "HISTORY",
    to: ROUTES.HISTORY,
    icon: BarChart2,
    match: (p) => p.includes("/history"),
  },
  {
    label: "WALLET",
    to: ROUTES.WALLET_DASHBOARD,
    icon: Wallet,
    match: (p) => p.includes("/wallet"),
  },
  {
    label: "DASHBOARD",
    to: ROUTES.DASHBOARD,
    icon: LayoutDashboard,
    match: (p) => p.includes("/dashboard") && !p.includes("/wallet"),
  },
  {
    label: "ACCOUNT",
    to: ROUTES.PROFILE,
    icon: UserCircle,
    match: (p) => p.includes("/profile"),
  },
  {
    label: "SUPPORT",
    to: ROUTES.SUPPORT,
    icon: HelpCircle,
    match: (p) => p.includes("/support"),
  },
  {
    label: "SETTINGS",
    to: ROUTES.SETTINGS,
    icon: Settings,
    match: (p) => p.includes("/settings"),
  },
];

export function TerminalIconRail() {
  const { pathname } = useLocation();
  const [expanded, setExpanded] = useState(false);

  return (
    <aside
      aria-label="Terminal quick navigation"
      className={`hidden shrink-0 flex-col items-center justify-between border-r border-[#292929] bg-[#0B0B0B] py-3 transition-[width] duration-200 lg:flex ${
        expanded ? "w-40" : "w-16"
      }`}
    >
      <div className="flex w-full flex-col items-center gap-1.5 px-1.5">
        {RAIL_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = item.match(pathname);
          return (
            <Link
              key={item.label}
              to={item.to}
              title={item.label}
              className={`group relative flex w-full items-center rounded-xl py-2.5 text-[10px] font-bold tracking-wider transition-all ${
                expanded ? "justify-start gap-2.5 px-3" : "flex-col gap-1"
              } ${
                active
                  ? "border border-gold/40 bg-gold/15 text-champagne shadow-[0_0_16px_rgba(214,169,79,0.18)]"
                  : "border border-transparent text-[#A3A3A3] hover:bg-[#151515] hover:text-white"
              }`}
            >
              <Icon className="h-4 w-4 shrink-0 transition-transform duration-150 group-hover:scale-105" />
              <span className={expanded ? "truncate" : "text-[9px]"}>
                {item.label}
              </span>
            </Link>
          );
        })}
      </div>

      <div className="flex w-full flex-col items-center gap-2 px-2">
        <button
          type="button"
          onClick={() => setExpanded((v) => !v)}
          aria-label={expanded ? "Collapse sidebar" : "Expand sidebar"}
          title={expanded ? "Collapse sidebar" : "Expand sidebar"}
          className="flex w-full items-center justify-center rounded-lg border border-[#292929] bg-[#141414] py-1.5 text-zinc-400 transition hover:border-gold/40 hover:text-champagne"
        >
          {expanded ? (
            <ChevronLeft className="h-3.5 w-3.5" />
          ) : (
            <ChevronRight className="h-3.5 w-3.5" />
          )}
        </button>
        <span className="block rounded border border-gold/30 bg-gold/10 px-1.5 py-0.5 text-[8px] font-bold tracking-widest text-champagne">
          DEMO
        </span>
      </div>
    </aside>
  );
}
