import { Minus, Plus, X } from "lucide-react";
import { useEffect, useState } from "react";
import {
  calculateAmountFromPercentage,
  calculateCapitalPercentage,
  calculateRemainingBalance,
  formatMoney,
  hasValidTradePrecision,
} from "../utils/payout";

interface TradeAmountInputProps {
  value: string;
  currency: string;
  minAmount: number;
  maxAmount: number;
  availableBalance?: number | null;
  accountMode?: "DEMO" | "REAL";
  suggestedAmounts?: number[];
  showPresets?: boolean;
  investmentMode?: "amount" | "percentage";
  onInvestmentModeChange?: (mode: "amount" | "percentage") => void;
  disabled?: boolean;
  onChange: (value: string) => void;
}

const DEFAULT_QUICK_AMOUNTS = [1, 5, 10, 20, 50, 100];
const QUICK_PERCENTAGES = [1, 2, 5, 10, 20, 25, 50];

export function TradeAmountInput({
  value,
  currency,
  minAmount,
  maxAmount,
  availableBalance = null,
  accountMode = "DEMO",
  suggestedAmounts = DEFAULT_QUICK_AMOUNTS,
  showPresets = true,
  investmentMode: controlledMode,
  onInvestmentModeChange,
  disabled = false,
  onChange,
}: TradeAmountInputProps) {
  const [localMode, setLocalMode] = useState<"amount" | "percentage">("amount");
  const mode = controlledMode ?? localMode;
  const setMode = (next: "amount" | "percentage") => {
    setLocalMode(next);
    onInvestmentModeChange?.(next);
  };

  const trimmed = value.trim();
  const numeric = Number(trimmed);
  const hasValue = trimmed.length > 0;
  const isNumericValid = hasValue && Number.isFinite(numeric);
  const isPrecisionValid = !hasValue || hasValidTradePrecision(trimmed);
  const isZeroOrNegative = isNumericValid && numeric <= 0;
  const isBelowMin = isNumericValid && numeric > 0 && numeric < minAmount;
  const isAboveMax = isNumericValid && numeric > maxAmount;
  const isExceedingBalance =
    accountMode === "DEMO" &&
    availableBalance !== null &&
    isNumericValid &&
    numeric > availableBalance;

  const capitalNum = availableBalance !== null && availableBalance > 0 ? availableBalance : 0;
  const computedPct =
    capitalNum > 0 && isNumericValid && numeric > 0
      ? calculateCapitalPercentage(trimmed, capitalNum)
      : "0.00";

  const [pctInput, setPctInput] = useState<string>(computedPct);

  useEffect(() => {
    if (mode === "amount") {
      setPctInput(computedPct);
    }
  }, [computedPct, mode]);

  let validationMessage: string | null = null;
  if (!hasValue) {
    validationMessage = "Enter a trade amount.";
  } else if (!isNumericValid) {
    validationMessage = "Enter a valid numeric trade amount.";
  } else if (!isPrecisionValid) {
    validationMessage = "Trade amount cannot exceed 2 decimal places.";
  } else if (isZeroOrNegative) {
    validationMessage = "Trade amount must be greater than zero.";
  } else if (isBelowMin) {
    validationMessage = `Minimum trade amount is ${formatMoney(minAmount)} ${currency}.`;
  } else if (isAboveMax) {
    validationMessage = `Maximum trade amount is ${formatMoney(maxAmount)} ${currency}.`;
  } else if (isExceedingBalance) {
    validationMessage = "Insufficient demo balance.";
  }

  const currencySymbol = currency === "USD" ? "$" : currency === "INR" ? "₹" : currency;

  const adjustAmount = (delta: number) => {
    const base = isNumericValid ? numeric : 0;
    const rawNext = base + delta;
    const clamped = Math.max(minAmount, Math.min(maxAmount, rawNext));
    const rounded = Math.round(clamped * 100) / 100;
    onChange(Number.isInteger(rounded) ? String(rounded) : rounded.toFixed(2));
  };

  const applyPercentage = (nextPctStr: string) => {
    setPctInput(nextPctStr);
    const parsedPct = Number(nextPctStr);
    if (!Number.isFinite(parsedPct) || parsedPct <= 0 || capitalNum <= 0) {
      return;
    }
    const clampedPct = Math.min(100, parsedPct);
    const derivedAmount = calculateAmountFromPercentage(String(clampedPct), capitalNum);
    onChange(derivedAmount);
  };

  const adjustPercentage = (delta: number) => {
    const base = Number(pctInput);
    const current = Number.isFinite(base) ? base : Number(computedPct);
    const next = Math.max(1, Math.min(100, Math.round((current + delta) * 100) / 100));
    applyPercentage(Number.isInteger(next) ? String(next) : next.toFixed(2));
  };

  const stepAmount = currency === "INR" ? 10 : 1;
  const presets = (
    suggestedAmounts.length > 0 && suggestedAmounts !== DEFAULT_QUICK_AMOUNTS
      ? suggestedAmounts
      : DEFAULT_QUICK_AMOUNTS
  ).filter((amt) => amt >= minAmount && amt <= maxAmount);

  const allocationPctNum = Math.max(0, Math.min(100, Number(computedPct) || 0));
  const remainingBalance =
    capitalNum > 0 ? calculateRemainingBalance(trimmed, capitalNum) : "0.00";

  return (
    <div className="space-y-2 pt-1">
      <div className="relative flex items-center rounded-lg border border-[#2A2A31] bg-[#0E0E10] px-2.5 pb-1.5 pt-2.5 transition-colors focus-within:border-[#C9A24B]/60">
        <span className="absolute -top-2 left-2.5 bg-[#101010] px-1 text-[10px] font-medium text-[#9A978F]">
          {mode === "percentage"
            ? "Investment (%)"
            : `Investment (${currencySymbol})`}
        </span>

        <button
          type="button"
          disabled={disabled}
          onClick={() =>
            mode === "percentage" ? adjustPercentage(-1) : adjustAmount(-stepAmount)
          }
          aria-label={
            mode === "percentage" ? "Decrease capital percentage" : "Decrease trade amount"
          }
          className="flex h-6 w-6 items-center justify-center rounded-full bg-[#222228] text-zinc-300 transition hover:bg-[#2E2E36] hover:text-white disabled:opacity-40"
        >
          <Minus className="h-3 w-3" />
        </button>

        <div className="relative flex flex-1 items-center">
          {mode === "percentage" ? (
            <>
              <input
                type="text"
                inputMode="decimal"
                value={pctInput}
                disabled={disabled}
                onChange={(e) => applyPercentage(e.target.value)}
                aria-label="Capital percentage"
                placeholder="1"
                className="w-full bg-transparent px-1 py-1 text-center font-mono text-sm font-semibold tabular-nums text-white placeholder:text-zinc-600 focus:outline-none disabled:opacity-50"
              />
              <span className="mr-1 font-mono text-xs font-semibold text-zinc-400">
                %
              </span>
            </>
          ) : (
            <>
              <input
                type="text"
                inputMode="decimal"
                value={value}
                disabled={disabled}
                onChange={(e) => onChange(e.target.value)}
                aria-label="Trade amount"
                placeholder="0.00"
                className="w-full bg-transparent px-1 py-1 text-center font-mono text-sm font-semibold tabular-nums text-white placeholder:text-zinc-600 focus:outline-none disabled:opacity-50"
              />
              <span className="mr-1 font-mono text-xs font-semibold text-zinc-400">
                {currencySymbol}
              </span>
              {hasValue && !disabled && (
                <button
                  type="button"
                  onClick={() => onChange("")}
                  aria-label="Clear trade amount"
                  title="Clear amount"
                  className="mr-1 rounded p-0.5 text-zinc-500 transition-colors hover:bg-[#222228] hover:text-zinc-200"
                >
                  <X className="h-3 w-3" />
                </button>
              )}
            </>
          )}
        </div>

        <button
          type="button"
          disabled={disabled}
          onClick={() =>
            mode === "percentage" ? adjustPercentage(1) : adjustAmount(stepAmount)
          }
          aria-label={
            mode === "percentage" ? "Increase capital percentage" : "Increase trade amount"
          }
          className="flex h-6 w-6 items-center justify-center rounded-full bg-[#222228] text-zinc-300 transition hover:bg-[#2E2E36] hover:text-white disabled:opacity-40"
        >
          <Plus className="h-3 w-3" />
        </button>
      </div>

      {/* Quotex-style SWITCH toggle matching SWITCH TIME */}
      <div className="flex items-center justify-center">
        <button
          type="button"
          disabled={disabled || capitalNum <= 0}
          onClick={() => {
            if (mode === "amount") {
              setPctInput(computedPct);
              setMode("percentage");
            } else {
              setMode("amount");
            }
          }}
          aria-label="Switch investment mode"
          className="text-[10px] font-bold uppercase tracking-wider text-sky-400 transition hover:text-sky-300 disabled:opacity-40"
        >
          SWITCH
        </button>
      </div>

      {/* Synchronized Capital Allocation & Remaining Balance */}
      {capitalNum > 0 && (
        <div className="space-y-1 px-0.5">
          <div className="flex items-center justify-between text-[10px] text-zinc-400">
            <span>
              {mode === "percentage"
                ? `Investment: ${formatMoney(isNumericValid ? numeric : 0)} ${currencySymbol}`
                : `Capital: ${computedPct}%`}
            </span>
            <span className="font-mono tabular-nums">
              Left: {formatMoney(remainingBalance)} {currencySymbol}
            </span>
          </div>
          <div className="h-1 w-full overflow-hidden rounded-full bg-[#1C1C22]">
            <div
              className={`h-full rounded-full transition-all duration-300 ${
                allocationPctNum > 50
                  ? "bg-amber-400"
                  : allocationPctNum > 20
                  ? "bg-[#C9A24B]"
                  : "bg-emerald-500"
              }`}
              style={{ width: `${Math.min(100, Math.max(0, allocationPctNum))}%` }}
            />
          </div>
        </div>
      )}

      {validationMessage && (
        <p role="alert" className="text-[11px] text-rose-400">
          {validationMessage}
        </p>
      )}

      {mode === "percentage" && (
        <div className="grid grid-cols-4 gap-1">
          {QUICK_PERCENTAGES.map((pct) => {
            const active = Math.abs(Number(pctInput) - pct) < 0.01;
            return (
              <button
                key={pct}
                type="button"
                disabled={disabled || capitalNum <= 0}
                onClick={() => applyPercentage(String(pct))}
                className={`rounded-md border py-1 font-mono text-[10px] font-medium transition-all ${
                  active
                    ? "border-sky-400 bg-sky-500/15 text-sky-300"
                    : "border-[#2A2A31] bg-[#0E0E10] text-zinc-300 hover:border-zinc-500 hover:text-white"
                } disabled:opacity-40`}
              >
                {pct}%
              </button>
            );
          })}
        </div>
      )}

      {mode === "amount" && showPresets && (
        <div className="grid grid-cols-4 gap-1">
          {(presets.length > 0 ? presets : DEFAULT_QUICK_AMOUNTS).map((preset) => {
            const active = isNumericValid && numeric === preset;
            return (
              <button
                key={preset}
                type="button"
                aria-label={String(preset)}
                disabled={disabled}
                onClick={() => onChange(String(preset))}
                className={`rounded-md border py-1 font-mono text-[10px] font-medium transition-all ${
                  active
                    ? "border-[#C9A24B] bg-[#C9A24B]/15 text-[#E3C77E]"
                    : "border-[#2A2A31] bg-[#0E0E10] text-zinc-300 hover:border-zinc-500 hover:text-white"
                } disabled:opacity-40`}
              >
                {currencySymbol}
                {preset.toLocaleString()}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
