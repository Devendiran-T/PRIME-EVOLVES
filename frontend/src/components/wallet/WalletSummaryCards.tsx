import { motion, useReducedMotion } from "framer-motion";
import { Lock, TrendingDown, TrendingUp, Wallet, Coins } from "lucide-react";
import type { WalletSummary } from "../../types/wallet";

interface WalletSummaryCardsProps {
  summary?: WalletSummary;
  isLoading: boolean;
}

function formatMoney(value: string | number, currency = "USD"): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(Number(value) || 0);
}

export function WalletSummaryCards({
  summary,
  isLoading,
}: WalletSummaryCardsProps) {
  const prefersReducedMotion = useReducedMotion();

  if (isLoading || !summary) {
    return (
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[1, 2, 3, 4].map((idx) => (
          <div
            key={idx}
            className="h-28 animate-pulse rounded-2xl border border-gold/15 bg-[#151515] p-5"
          />
        ))}
      </div>
    );
  }

  const { wallet } = summary;
  const netPnl = Number(wallet.net_pnl);
  const pnlPositive = netPnl >= 0;

  const cards = [
    {
      label: "Total Balance",
      value: formatMoney(wallet.current_balance, wallet.currency),
      sub: "Total virtual DEMO equity",
      icon: Wallet,
      valueClass: "text-white",
    },
    {
      label: "Available Balance",
      value: formatMoney(wallet.available_balance, wallet.currency),
      sub: "Ready for demo trading",
      icon: Coins,
      valueClass: "text-champagne",
    },
    {
      label: "Reserved Balance",
      value: formatMoney(wallet.reserved_balance, wallet.currency),
      sub: `${summary.open_trades_count} open demo trade${summary.open_trades_count === 1 ? "" : "s"}`,
      icon: Lock,
      valueClass: "text-white",
    },
    {
      label: "Net Demo P&L",
      value: `${pnlPositive ? "+" : ""}${formatMoney(netPnl, wallet.currency)}`,
      sub: pnlPositive ? "Cumulative net profit" : "Cumulative net loss",
      icon: pnlPositive ? TrendingUp : TrendingDown,
      valueClass: pnlPositive ? "text-[#20C997]" : "text-[#F05D5E]",
    },
  ];

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {cards.map((card, idx) => {
        const Icon = card.icon;
        return (
          <motion.div
            key={card.label}
            initial={prefersReducedMotion ? false : { opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay: idx * 0.05 }}
            className="group rounded-2xl border border-gold/20 bg-[#151515] p-5 transition hover:-translate-y-0.5 hover:border-gold/45 hover:bg-[#191714]"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium uppercase tracking-wider text-zinc-400">
                {card.label}
              </span>
              <span className="flex h-9 w-9 items-center justify-center rounded-xl border border-gold/25 bg-gold/10 text-gold">
                <Icon className="h-4 w-4" />
              </span>
            </div>
            <div className={`mt-3 font-mono text-2xl font-bold ${card.valueClass}`}>
              {card.value}
            </div>
            <p className="mt-1 text-xs text-zinc-500">{card.sub}</p>
          </motion.div>
        );
      })}
    </div>
  );
}
