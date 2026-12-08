import type { HistoryOverview } from "../../services/historyService";

interface HistoryOverviewCardsProps {
  overview: HistoryOverview | null;
}

export function HistoryOverviewCards({ overview }: HistoryOverviewCardsProps) {
  const net = Number(overview?.net_trading_result ?? 0);

  const cards = [
    { label: "Total Trades", value: String(overview?.total_trades ?? 0), accent: "text-white" },
    { label: "Open Trades", value: String(overview?.open_trades ?? 0), accent: "text-amber-300" },
    {
      label: "Win / Loss",
      value: `${overview?.winning_trades ?? 0}W / ${overview?.losing_trades ?? 0}L`,
      accent: "text-champagne",
    },
    {
      label: "Net Trading P&L",
      value: `${net >= 0 ? "+" : ""}$${net.toFixed(2)}`,
      accent: net >= 0 ? "text-emerald-400" : "text-rose-400",
    },
    {
      label: "Sandbox Deposits",
      value: `$${Number(overview?.total_deposits ?? 0).toFixed(2)}`,
      accent: "text-emerald-300",
    },
    {
      label: "Sandbox Withdrawals",
      value: `$${Number(overview?.total_withdrawals ?? 0).toFixed(2)}`,
      accent: "text-amber-300",
    },
    {
      label: "Sandbox Rewards",
      value: `$${Number(overview?.total_rewards ?? 0).toFixed(2)}`,
      accent: "text-gold",
    },
  ];

  return (
    <div className="grid gap-3 grid-cols-2 sm:grid-cols-4 lg:grid-cols-7">
      {cards.map((c) => (
        <div
          key={c.label}
          className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5"
        >
          <p className="text-[10px] font-semibold uppercase tracking-wider text-textSecondary">
            {c.label}
          </p>
          <p className={`mt-1.5 font-mono text-sm font-bold ${c.accent}`}>
            {c.value}
          </p>
        </div>
      ))}
    </div>
  );
}
