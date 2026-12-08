/**
 * Decimal-safe payout calculation using integer cent/micro-unit arithmetic
 * to avoid IEEE-754 floating-point rounding drift.
 */
export function hasValidTradePrecision(amountStr: string): boolean {
  const trimmed = amountStr.trim();
  if (!trimmed) return false;
  return /^\d+(\.\d{1,2})?$/.test(trimmed);
}

export function formatMoney(value: string | number, decimals = 2): string {
  const num = typeof value === "number" ? value : Number(value);
  if (!Number.isFinite(num)) return "0.00";
  return num.toLocaleString(undefined, {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  });
}

export function calculatePotentialPayout(
  amountStr: string,
  payoutPercentageStr: string | null
): {
  valid: boolean;
  amount: string;
  payoutPercentage: string | null;
  potentialProfit: string | null;
  potentialReturn: string | null;
} {
  const trimmed = amountStr.trim();
  const parsedAmount = Number(trimmed);
  if (
    !trimmed ||
    !hasValidTradePrecision(trimmed) ||
    !Number.isFinite(parsedAmount) ||
    parsedAmount <= 0
  ) {
    return {
      valid: false,
      amount: "0.00",
      payoutPercentage: payoutPercentageStr,
      potentialProfit: null,
      potentialReturn: null,
    };
  }

  if (payoutPercentageStr === null || payoutPercentageStr === "") {
    return {
      valid: true,
      amount: parsedAmount.toFixed(2),
      payoutPercentage: null,
      potentialProfit: null,
      potentialReturn: null,
    };
  }

  const parsedPayout = Number(payoutPercentageStr);
  if (!Number.isFinite(parsedPayout) || parsedPayout <= 0) {
    return {
      valid: true,
      amount: parsedAmount.toFixed(2),
      payoutPercentage: null,
      potentialProfit: null,
      potentialReturn: null,
    };
  }

  // Scale to 1e4 integer precision for exact calculation
  const amountScaled = Math.round(parsedAmount * 100);
  const payoutScaled = Math.round(parsedPayout * 100);
  const profitCents = Math.round((amountScaled * payoutScaled) / 10000);
  const totalCents = amountScaled + profitCents;

  return {
    valid: true,
    amount: (amountScaled / 100).toFixed(2),
    payoutPercentage: parsedPayout.toFixed(0),
    potentialProfit: (profitCents / 100).toFixed(2),
    potentialReturn: (totalCents / 100).toFixed(2),
  };
}

/**
 * Compute capital allocation percentage: (Investment Amount / Available Capital) * 100
 * using integer-cent scaling.
 */
export function calculateCapitalPercentage(
  amountStr: string,
  availableCapitalStr: string | number
): string {
  const amount = Number(amountStr);
  const capital = Number(availableCapitalStr);
  if (!Number.isFinite(amount) || amount <= 0 || !Number.isFinite(capital) || capital <= 0) {
    return "0.00";
  }
  const amountCents = Math.round(amount * 100);
  const capitalCents = Math.round(capital * 100);
  if (capitalCents <= 0) return "0.00";
  const pctBasisPoints = Math.round((amountCents * 10000) / capitalCents);
  return (pctBasisPoints / 100).toFixed(2);
}

/**
 * Compute investment amount from capital percentage: Available Capital * Selected Percentage / 100
 * rounded to 2 decimal places.
 */
export function calculateAmountFromPercentage(
  percentageStr: string,
  availableCapitalStr: string | number
): string {
  const pct = Number(percentageStr);
  const capital = Number(availableCapitalStr);
  if (!Number.isFinite(pct) || pct <= 0 || !Number.isFinite(capital) || capital <= 0) {
    return "0.00";
  }
  const capitalCents = Math.round(capital * 100);
  const pctBasisPoints = Math.round(pct * 100);
  const amountCents = Math.round((capitalCents * pctBasisPoints) / 10000);
  const value = amountCents / 100;
  return Number.isInteger(value) ? String(value) : value.toFixed(2);
}

export function calculateRemainingBalance(
  amountStr: string,
  availableCapitalStr: string | number
): string {
  const amount = Number(amountStr);
  const capital = Number(availableCapitalStr);
  if (!Number.isFinite(capital) || capital <= 0) return "0.00";
  const safeAmount = Number.isFinite(amount) && amount > 0 ? amount : 0;
  const remainingCents = Math.max(0, Math.round(capital * 100) - Math.round(safeAmount * 100));
  return (remainingCents / 100).toFixed(2);
}
