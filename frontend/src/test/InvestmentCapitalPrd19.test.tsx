import { fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it } from "vitest";
import { PayoutDisplay } from "../features/terminal/components/PayoutDisplay";
import { TradeAmountInput } from "../features/terminal/components/TradeAmountInput";
import { useTerminalStore } from "../features/terminal/stores/useTerminalStore";
import {
  calculateAmountFromPercentage,
  calculateCapitalPercentage,
  calculatePotentialPayout,
  calculateRemainingBalance,
} from "../features/terminal/utils/payout";

function ControlledTradeAmountWrapper({
  initialAmount = "1",
  currency = "USD",
  minAmount = 1,
  maxAmount = 1000,
  availableBalance = 100,
}: {
  initialAmount?: string;
  currency?: string;
  minAmount?: number;
  maxAmount?: number;
  availableBalance?: number;
}) {
  const [amount, setAmount] = useState(initialAmount);
  return (
    <div>
      <TradeAmountInput
        value={amount}
        currency={currency}
        minAmount={minAmount}
        maxAmount={maxAmount}
        availableBalance={availableBalance}
        onChange={setAmount}
      />
      <PayoutDisplay amount={amount} payoutPercentage="85.00" currency={currency} />
    </div>
  );
}

describe("PRD 19 Investment Amount, Capital Percentage & Payout Management", () => {
  it("defaults terminal tradeAmount to $1 and investmentMode to amount", () => {
    const state = useTerminalStore.getState();
    expect(state.tradeAmount).toBe("1");
    expect(state.investmentMode).toBe("amount");
  });

  it("computes capital percentage, amount from percentage, remaining balance, and payout accurately", () => {
    expect(calculateCapitalPercentage("10", "100")).toBe("10.00");
    expect(calculateCapitalPercentage("1", "100")).toBe("1.00");
    expect(calculateAmountFromPercentage("10", "100")).toBe("10");
    expect(calculateAmountFromPercentage("25", "100")).toBe("25");
    expect(calculateRemainingBalance("10", "100")).toBe("90.00");

    const payout = calculatePotentialPayout("10", "85");
    expect(payout.potentialProfit).toBe("8.50");
    expect(payout.potentialReturn).toBe("18.50");
  });

  it("switches between amount presets and capital percentage chips with synchronized payout", () => {
    render(<ControlledTradeAmountWrapper initialAmount="1" availableBalance={100} />);

    // Default amount mode shows $1, $10 presets and Capital: 1.00%
    expect(screen.getByText(/Capital: 1\.00%/i)).toBeInTheDocument();
    expect(screen.getByText(/Left: 99\.00 \$/i)).toBeInTheDocument();

    // Switch to percentage mode
    fireEvent.click(screen.getByRole("button", { name: "Switch investment mode" }));
    expect(screen.getByRole("textbox", { name: "Capital percentage" })).toBeInTheDocument();

    // Select 10% chip -> $10 investment, $90 left, $8.50 profit, $18.50 payout
    fireEvent.click(screen.getByRole("button", { name: "10%" }));
    expect(screen.getByText(/Investment: 10\.00 \$/i)).toBeInTheDocument();
    expect(screen.getByText(/Left: 90\.00 \$/i)).toBeInTheDocument();
    expect(screen.getByText("18.50 USD")).toBeInTheDocument();
    expect(screen.getByText("Profit: +8.50 USD")).toBeInTheDocument();

    // Custom percentage input 25% -> $25 investment
    fireEvent.change(screen.getByRole("textbox", { name: "Capital percentage" }), {
      target: { value: "25" },
    });
    expect(screen.getByText(/Investment: 25\.00 \$/i)).toBeInTheDocument();
    expect(screen.getByText(/Left: 75\.00 \$/i)).toBeInTheDocument();
  });

  it("validates amount exceeding available balance and INR currency display", () => {
    render(
      <ControlledTradeAmountWrapper
        initialAmount="10"
        currency="INR"
        minAmount={10}
        maxAmount={50000}
        availableBalance={100}
      />
    );
    expect(screen.getByText(/Left: 90\.00 ₹/i)).toBeInTheDocument();

    fireEvent.change(screen.getByRole("textbox", { name: "Trade amount" }), {
      target: { value: "150" },
    });
    expect(screen.getByRole("alert")).toHaveTextContent("Insufficient demo balance.");
  });
});
