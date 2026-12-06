/**
 * Decimal-safe payout calculation using integer cent/micro-unit arithmetic
 * to avoid IEEE-754 floating-point rounding drift.
 */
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
  const parsedAmount = Number(amountStr);
  if (!Number.isFinite(parsedAmount) || parsedAmount <= 0) {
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
