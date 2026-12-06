import { motion, useReducedMotion } from "framer-motion";
import { RefreshCw, RotateCcw, ShieldAlert, History } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import type { WalletSummary } from "../../types/wallet";

interface WalletBalanceCardProps {
  summary?: WalletSummary;
  isLoading: boolean;
  isRefreshing: boolean;
  onRefresh: () => void;
  onOpenReset: () => void;
  transactionsHref?: string;
}

function formatMoney(value: string | number, currency = "USD"): string {
  const num = Number(value) || 0;
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(num);
}

function AnimatedBalance({
  target,
  currency,
}: {
  target: number;
  currency: string;
}) {
  const prefersReducedMotion = useReducedMotion();
  const [display, setDisplay] = useState(target);

  useEffect(() => {
    if (prefersReducedMotion) {
      setDisplay(target);
      return;
    }
    const start = display;
    const diff = target - start;
    if (Math.abs(diff) < 0.01) {
      setDisplay(target);
      return;
    }
    const duration = 450;
    const startTime = performance.now();
    let frameId = 0;

    const tick = (now: number) => {
      const progress = Math.min(1, (now - startTime) / duration);
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(start + diff * eased);
      if (progress < 1) {
        frameId = requestAnimationFrame(tick);
      }
    };
    frameId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(frameId);
  }, [target, prefersReducedMotion]);

  return <>{formatMoney(display, currency)}</>;
}

export function WalletBalanceCard({
  summary,
  isLoading,
  isRefreshing,
  onRefresh,
  onOpenReset,
  transactionsHref = "/dashboard/wallet/transactions",
}: WalletBalanceCardProps) {
  const prefersReducedMotion = useReducedMotion();

  if (isLoading || !summary) {
    return (
      <div className="animate-pulse rounded-2xl border border-gold/20 bg-[#151515] p-6 sm:p-8">
        <div className="h-4 w-40 rounded bg-white/10" />
        <div className="mt-4 h-10 w-64 rounded bg-white/10" />
        <div className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-4">
          <div className="h-14 rounded-xl bg-white/5" />
          <div className="h-14 rounded-xl bg-white/5" />
          <div className="h-14 rounded-xl bg-white/5" />
          <div className="h-14 rounded-xl bg-white/5" />
        </div>
      </div>
    );
  }

  const { wallet } = summary;
  const totalBalance = Number(wallet.current_balance);

  return (
    <motion.div
      initial={prefersReducedMotion ? false : { opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
      className="relative overflow-hidden rounded-2xl border border-gold/25 bg-gradient-to-br from-[#191611] via-[#121212] to-[#0a0a0a] p-6 shadow-[0_24px_60px_rgba(0,0,0,0.65)] sm:p-8"
    >
      {/* Subtle animated gold highlight */}
      {!prefersReducedMotion && (
        <motion.div
          aria-hidden="true"
          animate={{ x: ["-40%", "140%"] }}
          transition={{ duration: 8, repeat: Infinity, ease: "linear" }}
          className="pointer-events-none absolute inset-y-0 w-1/3 bg-gradient-to-r from-transparent via-gold/10 to-transparent blur-xl"
        />
      )}

      <div className="relative flex flex-col justify-between gap-6 lg:flex-row lg:items-start">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <span className="text-xs font-semibold uppercase tracking-[0.22em] text-champagne">
              DEMO ACCOUNT BALANCE
            </span>
            <span className="rounded-full border border-gold/40 bg-gold/15 px-2.5 py-0.5 text-[10px] font-bold tracking-wider text-champagne">
              {wallet.account_number}
            </span>
            <span className="inline-flex items-center gap-1 rounded-full border border-white/10 bg-white/5 px-2.5 py-0.5 text-[10px] font-medium text-zinc-400">
              <ShieldAlert className="h-3 w-3 text-gold" />
              VIRTUAL FUNDS ONLY
            </span>
          </div>

          <div className="mt-3 font-mono text-4xl font-extrabold tracking-tight text-white sm:text-5xl">
            <AnimatedBalance target={totalBalance} currency={wallet.currency} />
          </div>

          <div className="mt-4 flex flex-wrap items-center gap-x-6 gap-y-2 text-sm">
            <div>
              <span className="text-zinc-400">Available Balance: </span>
              <span className="font-mono font-semibold text-white">
                {formatMoney(wallet.available_balance, wallet.currency)}
              </span>
            </div>
            <div>
              <span className="text-zinc-400">Reserved in Open Trades: </span>
              <span className="font-mono font-semibold text-champagne">
                {formatMoney(wallet.reserved_balance, wallet.currency)}
              </span>
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={onRefresh}
            disabled={isRefreshing}
            className="inline-flex items-center gap-2 rounded-full border border-gold/30 bg-white/[0.03] px-4 py-2 text-xs font-semibold text-white transition hover:border-gold hover:bg-white/[0.08] disabled:opacity-60"
          >
            <RefreshCw
              className={`h-3.5 w-3.5 text-gold ${isRefreshing ? "animate-spin" : ""}`}
            />
            Refresh
          </button>

          <Link
            to={transactionsHref}
            className="inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/[0.03] px-4 py-2 text-xs font-semibold text-zinc-200 transition hover:border-gold/50 hover:text-white"
          >
            <History className="h-3.5 w-3.5 text-champagne" />
            Transactions
          </Link>

          <button
            type="button"
            onClick={onOpenReset}
            className="pe-gold-button inline-flex items-center gap-2 rounded-full px-5 py-2 text-xs font-bold"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset Demo Balance
          </button>
        </div>
      </div>

      {/* Profit / Loss footer strip */}
      <div className="relative mt-6 grid grid-cols-2 gap-4 border-t border-white/10 pt-5 sm:grid-cols-4">
        <div>
          <p className="text-[11px] uppercase tracking-wider text-zinc-400">
            Total Demo Profit
          </p>
          <p className="mt-1 font-mono text-base font-bold text-[#20C997]">
            +{formatMoney(wallet.total_profit, wallet.currency)}
          </p>
        </div>
        <div>
          <p className="text-[11px] uppercase tracking-wider text-zinc-400">
            Total Demo Loss
          </p>
          <p className="mt-1 font-mono text-base font-bold text-[#F05D5E]">
            -{formatMoney(wallet.total_loss, wallet.currency)}
          </p>
        </div>
        <div>
          <p className="text-[11px] uppercase tracking-wider text-zinc-400">
            Open Trades
          </p>
          <p className="mt-1 font-mono text-base font-bold text-white">
            {summary.open_trades_count}
          </p>
        </div>
        <div>
          <p className="text-[11px] uppercase tracking-wider text-zinc-400">
            Ledger Integrity
          </p>
          <p
            className={`mt-1 text-xs font-semibold ${
              summary.reconciled ? "text-[#20C997]" : "text-[#F05D5E]"
            }`}
          >
            {summary.reconciled ? "Reconciled" : "Mismatch Detected"}
          </p>
        </div>
      </div>
    </motion.div>
  );
}
