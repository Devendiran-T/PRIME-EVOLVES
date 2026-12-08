import {
  ArrowDownToLine,
  ArrowUpFromLine,
  CandlestickChart,
  HelpCircle,
  History,
  LineChart,
  ReceiptText,
  UserCheck,
} from "lucide-react";
import { Link } from "react-router-dom";
import { ROUTES } from "../../../constants/routes";

const QUICK_ACTIONS = [
  {
    label: "Start Trading",
    sub: "Open Quotex-style terminal",
    to: ROUTES.TRADE,
    icon: CandlestickChart,
    highlight: true,
  },
  {
    label: "View Markets",
    sub: "LIVE & OTC asset explorer",
    to: ROUTES.MARKETS,
    icon: LineChart,
  },
  {
    label: "Deposit",
    sub: "Real funding disabled",
    to: ROUTES.DEPOSIT,
    icon: ArrowDownToLine,
  },
  {
    label: "Withdraw",
    sub: "Real payouts disabled",
    to: ROUTES.WITHDRAW,
    icon: ArrowUpFromLine,
  },
  {
    label: "Trading History",
    sub: "Open & settled trades",
    to: ROUTES.HISTORY,
    icon: History,
  },
  {
    label: "Transactions",
    sub: "Immutable demo ledger",
    to: ROUTES.TRANSACTIONS,
    icon: ReceiptText,
  },
  {
    label: "Complete Verification",
    sub: "KYC identity status",
    to: ROUTES.VERIFICATION,
    icon: UserCheck,
  },
  {
    label: "Contact Support",
    sub: "Help centre & inquiries",
    to: ROUTES.SUPPORT,
    icon: HelpCircle,
  },
];

export function DashboardQuickActions() {
  return (
    <section aria-label="Quick actions" className="space-y-3">
      <h2 className="text-sm font-bold text-white">Quick Actions</h2>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 xl:grid-cols-8">
        {QUICK_ACTIONS.map((action) => {
          const Icon = action.icon;
          return (
            <Link
              key={action.to}
              to={action.to}
              className={`group flex flex-col justify-between rounded-xl border p-3.5 transition-all duration-150 hover:-translate-y-0.5 ${
                action.highlight
                  ? "border-gold/50 bg-gradient-to-br from-gold/20 to-obsidianCard hover:border-champagne"
                  : "border-borderSubtle bg-obsidianCard hover:border-gold/40"
              }`}
            >
              <div
                className={`flex h-8 w-8 items-center justify-center rounded-lg ${
                  action.highlight
                    ? "bg-gold text-black"
                    : "border border-borderSubtle bg-obsidianPanel text-gold"
                }`}
              >
                <Icon className="h-4 w-4" />
              </div>
              <div className="mt-3">
                <p className="text-xs font-semibold text-white group-hover:text-champagne">
                  {action.label}
                </p>
                <p className="mt-0.5 text-[10px] text-textSecondary">
                  {action.sub}
                </p>
              </div>
            </Link>
          );
        })}
      </div>
    </section>
  );
}
