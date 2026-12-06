import { useQuery, useQueryClient } from "@tanstack/react-query";
import { StatusBadge } from "../../../components/common/StatusBadge";
import { accountService } from "../../../services/accountService";
import { extractApiErrorMessage } from "../../../services/apiClient";
import { tradeService } from "../../../services/tradeService";
import { useAuthStore } from "../../../stores/useAuthStore";
import type { Asset } from "../../../types/market";
import { useTerminalStore } from "../stores/useTerminalStore";
import type { TradeDirection } from "../types/terminal";
import { CallButton } from "./CallButton";
import { ExpirySelector } from "./ExpirySelector";
import { PayoutDisplay } from "./PayoutDisplay";
import { PutButton } from "./PutButton";
import { TradeAmountInput } from "./TradeAmountInput";

interface TradingPanelProps {
  asset: Asset | null;
}

export function TradingPanel({ asset }: TradingPanelProps) {
  const queryClient = useQueryClient();
  const { activeAccount, setActiveAccount } = useAuthStore();
  const {
    expirySeconds,
    setExpirySeconds,
    tradeAmount,
    setTradeAmount,
    confirmBeforeTrade,
    setConfirmBeforeTrade,
    pendingDirection,
    tradeState,
    tradeFeedback,
    setTradeInteraction,
  } = useTerminalStore();

  const openTradesQuery = useQuery({
    queryKey: ["open-trades"],
    queryFn: () => tradeService.listOpenTrades(),
    refetchInterval: 5000,
    retry: false,
  });
  const openTrades = openTradesQuery.data?.items ?? [];

  const minAmount = asset ? Number(asset.min_trade_amount) : 1;
  const maxAmount = asset ? Number(asset.max_trade_amount) : 1000;
  const currency = activeAccount?.currency ?? "USD";

  const isSubmitting =
    tradeState === "validating" || tradeState === "submitting";

  const validateAndSubmit = async (direction: TradeDirection) => {
    if (isSubmitting) return;

    setTradeInteraction("validating", "Validating trade parameters...", direction);

    if (!asset) {
      setTradeInteraction("rejected", "Select an instrument before placing a trade.");
      return;
    }
    if (!asset.is_tradable || asset.status !== "ACTIVE") {
      setTradeInteraction(
        "rejected",
        `${asset.symbol} is currently ${asset.status} and unavailable for trading.`
      );
      return;
    }
    if (!activeAccount || activeAccount.account_type !== "DEMO") {
      setTradeInteraction(
        "rejected",
        "An active DEMO account is required. Real-money execution is disabled."
      );
      return;
    }

    const numericAmount = Number(tradeAmount);
    if (
      !Number.isFinite(numericAmount) ||
      numericAmount < minAmount ||
      numericAmount > maxAmount
    ) {
      setTradeInteraction(
        "rejected",
        `Amount must be between ${minAmount} and ${maxAmount} ${currency}.`
      );
      return;
    }

    if (
      asset.supported_expiry_options.length > 0 &&
      !asset.supported_expiry_options.includes(expirySeconds)
    ) {
      setTradeInteraction(
        "rejected",
        "Selected expiry is not supported by this instrument."
      );
      return;
    }

    if (confirmBeforeTrade && tradeState !== "confirmation_required") {
      setTradeInteraction(
        "confirmation_required",
        `Confirm ${direction} ${asset.symbol} for ${numericAmount} ${currency}?`,
        direction
      );
      return;
    }

    setTradeInteraction("submitting", `Submitting ${direction} order...`, direction);
    try {
      const idempotencyKey =
        typeof crypto !== "undefined" && crypto.randomUUID
          ? crypto.randomUUID()
          : `trd-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;

      const created = await tradeService.placeTrade({
        account_id: activeAccount.id,
        asset_id: asset.id,
        market_type: asset.market_type,
        direction,
        amount: numericAmount.toFixed(2),
        expiry_seconds: expirySeconds,
        idempotency_key: idempotencyKey,
      });

      setTradeInteraction(
        "accepted",
        `${created.direction} ${asset.symbol} accepted @ ${created.entry_price} (${created.public_trade_id}).`
      );

      const updatedAcc = await accountService.getActiveAccount();
      setActiveAccount(updatedAcc);
      queryClient.invalidateQueries({ queryKey: ["open-trades"] });
      queryClient.invalidateQueries({ queryKey: ["trade-history"] });
    } catch (err) {
      setTradeInteraction("rejected", extractApiErrorMessage(err));
    }
  };

  return (
    <aside
      aria-label="Trading control panel"
      className="flex w-full shrink-0 flex-col gap-4 border-t border-[#292929] bg-[#101010] p-4 lg:w-76 lg:border-l lg:border-t-0"
    >
      {/* Selected Asset Header */}
      <div className="flex items-center justify-between border-b border-[#292929] pb-3">
        <div>
          <p className="font-mono text-sm font-bold text-white">
            {asset ? asset.symbol : "No Asset"}
          </p>
          <p className="text-[11px] text-slate-400">
            {asset ? asset.display_name : "Select an instrument"}
          </p>
        </div>
        {asset && (
          <StatusBadge
            label={asset.market_type}
            variant={asset.market_type === "LIVE" ? "success" : "warning"}
          />
        )}
      </div>

      <ExpirySelector
        supportedOptions={asset?.supported_expiry_options ?? []}
        value={expirySeconds}
        onChange={setExpirySeconds}
      />

      <TradeAmountInput
        value={tradeAmount}
        currency={currency}
        minAmount={minAmount}
        maxAmount={maxAmount}
        onChange={setTradeAmount}
      />

      <PayoutDisplay
        amount={tradeAmount}
        payoutPercentage={asset?.payout_percentage ?? null}
        currency={currency}
      />

      <label className="flex items-center gap-2 text-[11px] text-slate-400">
        <input
          type="checkbox"
          checked={confirmBeforeTrade}
          onChange={(e) => setConfirmBeforeTrade(e.target.checked)}
          className="rounded border-borderSubtle bg-canvas"
        />
        <span>Require confirmation before submit</span>
      </label>

      {tradeState === "confirmation_required" && pendingDirection && (
        <div className="space-y-2 rounded-lg border border-amber-500/40 bg-amber-500/10 p-2.5 text-xs text-amber-200">
          <p>{tradeFeedback}</p>
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => validateAndSubmit(pendingDirection)}
              className="flex-1 rounded-lg bg-gradient-to-r from-gold to-champagne py-1.5 font-semibold text-[#050505]"
            >
              Confirm
            </button>
            <button
              type="button"
              onClick={() => setTradeInteraction("idle", null, null)}
              className="flex-1 rounded border border-borderSubtle py-1 text-slate-300"
            >
              Cancel
            </button>
          </div>
        </div>
      )}

      <div className="space-y-2.5">
        <CallButton
          disabled={!asset || isSubmitting}
          loading={isSubmitting}
          onClick={() => validateAndSubmit("CALL")}
        />
        <PutButton
          disabled={!asset || isSubmitting}
          loading={isSubmitting}
          onClick={() => validateAndSubmit("PUT")}
        />
      </div>

      {tradeFeedback && tradeState !== "confirmation_required" && (
        <div
          role="status"
          className={`rounded-md border p-2.5 text-[11px] ${
            tradeState === "accepted"
              ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
              : tradeState === "error" || tradeState === "rejected"
              ? "border-amber-500/30 bg-amber-500/10 text-amber-200"
              : "border-borderSubtle bg-canvas text-slate-300"
          }`}
        >
          {tradeFeedback}
        </div>
      )}

      {/* Quotex-style Right-Side Active Trades Summary */}
      <div className="mt-auto border-t border-[#292929] pt-3">
        <div className="flex items-center justify-between text-xs">
          <span className="font-semibold text-white">Trades</span>
          <span className="rounded-full border border-gold/30 bg-gold/10 px-2 py-0.5 font-mono text-[10px] font-bold text-champagne">
            {openTrades.length}
          </span>
        </div>
        {openTrades.length === 0 ? (
          <p className="mt-2 text-[11px] text-[#A3A3A3]">
            No active trades. Select CALL or PUT to open a demo position.
          </p>
        ) : (
          <div className="mt-2 max-h-36 space-y-1.5 overflow-y-auto">
            {openTrades.slice(0, 5).map((t) => (
              <div
                key={t.id}
                className="flex items-center justify-between rounded-lg border border-[#292929] bg-[#151515] px-2.5 py-1.5 text-[11px]"
              >
                <div>
                  <div className="font-mono font-semibold text-white">
                    {t.asset_symbol ?? `#${t.asset_id}`}
                  </div>
                  <div
                    className={`text-[10px] font-bold ${
                      t.direction === "CALL" ? "text-[#20C997]" : "text-[#F05D5E]"
                    }`}
                  >
                    {t.direction} · {Number(t.amount).toFixed(2)}
                  </div>
                </div>
                <span className="font-mono text-[10px] text-champagne">
                  {t.status}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </aside>
  );
}
