import { motion, useReducedMotion } from "framer-motion";
import { AlertTriangle, ArrowDown, ArrowUp, Lock, ShieldCheck, X } from "lucide-react";
import { useEffect } from "react";
import { StatusBadge } from "../../../components/common/StatusBadge";
import type { OrderPreviewResponse } from "../../../services/tradeService";
import type { MarketType } from "../../../types/market";
import type { TradeDirection } from "../types/terminal";
import { formatExpiryLabel } from "./ExpirySelector";
import { calculatePotentialPayout, formatMoney } from "../utils/payout";

interface OrderPreviewModalProps {
  open: boolean;
  assetName: string;
  assetSymbol: string;
  marketMode: MarketType;
  accountType: "DEMO" | "REAL";
  currency: string;
  direction: TradeDirection;
  amount: string;
  expirySeconds: number;
  payoutPercentage: string | null;
  referencePrice: string | null;
  marketDataTimestamp: string | null;
  previewData: OrderPreviewResponse | null;
  previewLoading: boolean;
  previewError: string | null;
  submitting: boolean;
  onConfirmDemo: () => void;
  onCancel: () => void;
}

export function OrderPreviewModal({
  open,
  assetName,
  assetSymbol,
  marketMode,
  accountType,
  currency,
  direction,
  amount,
  expirySeconds,
  payoutPercentage,
  referencePrice,
  marketDataTimestamp,
  previewData,
  previewLoading,
  previewError,
  submitting,
  onConfirmDemo,
  onCancel,
}: OrderPreviewModalProps) {
  const prefersReducedMotion = useReducedMotion();

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape" && !submitting) {
        onCancel();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, submitting, onCancel]);

  if (!open) return null;

  const isCall = direction === "CALL";
  const isReal = accountType === "REAL";
  const effPayoutPct =
    previewData?.payout_percentage ?? payoutPercentage;
  const fallbackCalc = calculatePotentialPayout(amount, effPayoutPct);
  const potentialProfit =
    previewData?.potential_profit ?? fallbackCalc.potentialProfit;
  const potentialReturn =
    previewData?.potential_return ?? fallbackCalc.potentialReturn;
  const effPrice = previewData?.reference_price ?? referencePrice;
  const effTimestamp = previewData?.market_data_timestamp ?? marketDataTimestamp;

  const serverErrors = previewData?.validation_errors ?? [];
  const blockingMessage =
    previewError ??
    (previewData && !previewData.can_execute_demo
      ? previewData.blocking_reason ?? serverErrors[0] ?? "Order validation failed."
      : null);

  const canConfirm =
    !isReal &&
    !previewLoading &&
    !submitting &&
    !previewError &&
    (previewData ? previewData.can_execute_demo : Boolean(effPrice && potentialProfit));

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-label="Order Preview and Confirmation"
    >
      <motion.div
        initial={prefersReducedMotion ? false : { opacity: 0, scale: 0.96, y: 8 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        transition={{ duration: 0.18, ease: "easeOut" }}
        className="w-full max-w-md rounded-2xl border border-gold/30 bg-[#101010] shadow-[0_24px_64px_rgba(0,0,0,0.85)]"
      >
        {/* Header */}
        <div className="flex items-center justify-between border-b border-[#242424] px-5 py-4">
          <div className="flex items-center gap-2.5">
            <ShieldCheck className="h-4 w-4 text-gold" />
            <h2 className="text-sm font-bold uppercase tracking-wider text-white">
              Order Preview
            </h2>
            <StatusBadge
              label={isReal ? "REAL (LOCKED)" : "DEMO ACCOUNT"}
              variant={isReal ? "danger" : "warning"}
            />
          </div>
          <button
            type="button"
            disabled={submitting}
            onClick={onCancel}
            aria-label="Close order preview"
            className="rounded-lg p-1 text-zinc-400 transition-colors hover:bg-[#1E1E1E] hover:text-white disabled:opacity-40"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-4 p-5">
          {/* Asset & Direction summary */}
          <div className="flex items-center justify-between rounded-xl border border-[#242424] bg-[#080808] px-4 py-3">
            <div>
              <div className="flex items-center gap-2">
                <span className="font-mono text-sm font-bold text-white">
                  {assetSymbol}
                </span>
                <StatusBadge
                  label={marketMode}
                  variant={marketMode === "LIVE" ? "success" : "warning"}
                />
              </div>
              <p className="mt-0.5 text-xs text-zinc-400">{assetName}</p>
            </div>

            <div
              className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold uppercase ${
                isCall
                  ? "bg-[#20C997]/15 text-[#20C997] border border-[#20C997]/40"
                  : "bg-[#F05D5E]/15 text-[#F05D5E] border border-[#F05D5E]/40"
              }`}
            >
              {isCall ? (
                <ArrowUp className="h-3.5 w-3.5 stroke-[2.5]" />
              ) : (
                <ArrowDown className="h-3.5 w-3.5 stroke-[2.5]" />
              )}
              <span>{direction}</span>
            </div>
          </div>

          {/* Real account disabled notice */}
          {isReal && (
            <div className="flex items-start gap-2.5 rounded-xl border border-rose-500/35 bg-rose-500/10 p-3 text-xs text-rose-200">
              <Lock className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
              <p>
                Real-money trade execution is unavailable until regulatory authorization and an approved execution provider are configured. Switch to DEMO mode to practice simulated trades.
              </p>
            </div>
          )}

          {/* Core order breakdown */}
          <div className="space-y-2 rounded-xl border border-[#242424] bg-[#080808] p-4 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-zinc-400">Account Type</span>
              <span className="font-semibold text-champagne">
                {isReal ? "REAL (Disabled)" : "DEMO (Virtual Funds)"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-zinc-400">Trade Amount</span>
              <span className="font-mono font-semibold text-white">
                {formatMoney(amount)} {currency}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-zinc-400">Expiry Duration</span>
              <span className="font-mono font-semibold text-white">
                {formatExpiryLabel(expirySeconds)} ({expirySeconds}s)
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-zinc-400">Current Reference Price</span>
              <span className="font-mono font-semibold text-white">
                {previewLoading
                  ? "Validating quote..."
                  : effPrice ?? "Unavailable"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-zinc-400">Market Data Timestamp</span>
              <span className="font-mono text-[11px] text-zinc-300">
                {effTimestamp
                  ? new Date(effTimestamp).toLocaleTimeString()
                  : "Unavailable"}
              </span>
            </div>
            <div className="my-1 border-t border-[#1E1E1E]" />
            <div className="flex items-center justify-between">
              <span className="text-zinc-400">Payout Percentage</span>
              <span className="font-mono font-semibold text-champagne">
                {effPayoutPct ? `${Number(effPayoutPct).toFixed(0)}%` : "Payout unavailable"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-zinc-400">Potential Profit</span>
              <span className="font-mono font-semibold text-[#20C997]">
                {potentialProfit ? `+${formatMoney(potentialProfit)} ${currency}` : "—"}
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-zinc-400">Total Potential Return</span>
              <span className="font-mono text-sm font-bold text-white">
                {potentialReturn ? `${formatMoney(potentialReturn)} ${currency}` : "—"}
              </span>
            </div>
          </div>

          {blockingMessage && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-xl border border-amber-500/35 bg-amber-500/10 p-3 text-xs text-amber-200"
            >
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-400" />
              <div className="space-y-1">
                <p className="font-medium">{blockingMessage}</p>
                {serverErrors.length > 1 && (
                  <ul className="list-disc pl-4 text-[11px] text-amber-300/90">
                    {serverErrors.slice(1).map((err) => (
                      <li key={err}>{err}</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          )}

          <p className="text-[10px] leading-relaxed text-zinc-500">
            {previewData?.disclaimer ??
              "DEMO order preview: Potential profit and total return are calculated from current contract payout configuration and are not guaranteed."}
          </p>

          <div className="flex items-center gap-2.5 pt-1">
            <button
              type="button"
              disabled={submitting}
              onClick={onCancel}
              className="flex-1 rounded-xl border border-[#2E2E2E] bg-[#151515] py-2.5 text-xs font-semibold text-zinc-200 transition-colors hover:bg-[#1E1E1E] hover:text-white disabled:opacity-40"
            >
              Cancel
            </button>
            <button
              type="button"
              disabled={!canConfirm}
              onClick={onConfirmDemo}
              className="flex-1 rounded-xl bg-gradient-to-r from-gold to-champagne py-2.5 text-xs font-bold uppercase tracking-wider text-[#050505] transition-opacity hover:opacity-95 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {submitting ? "Submitting..." : "Confirm Demo Trade"}
            </button>
          </div>
        </div>
      </motion.div>
    </div>
  );
}
