import { ArrowDown, ArrowUp, Clock, DollarSign, ListFilter, Sliders, X } from "lucide-react";
import { useState } from "react";
import { useAuthStore } from "../../../stores/useAuthStore";
import type { Asset } from "../../../types/market";
import { useTerminalStore } from "../stores/useTerminalStore";
import type { MarketConnectionStatus } from "../types/terminal";
import { formatMoney } from "../utils/payout";
import { ExpirySelector, formatExpiryLabel } from "./ExpirySelector";
import { TradeAmountInput } from "./TradeAmountInput";
import { TradingPanel } from "./TradingPanel";

interface MobileTerminalLayoutProps {
  selectedAsset: Asset | null;
  connectionStatus?: MarketConnectionStatus;
}

type MobileSheetMode = "none" | "amount" | "expiry" | "ticket";

export function MobileTerminalLayout({
  selectedAsset,
  connectionStatus = "unavailable",
}: MobileTerminalLayoutProps) {
  const { activeAccount } = useAuthStore();
  const {
    expirySeconds,
    setExpirySeconds,
    tradeAmount,
    setTradeAmount,
    mobileTradeSheetOpen,
    setMobileTradeSheetOpen,
    setMobileAssetDrawerOpen,
    panelAccountMode,
  } = useTerminalStore();

  const [sheetMode, setSheetMode] = useState<MobileSheetMode>("none");
  const isSheetOpen = mobileTradeSheetOpen || sheetMode !== "none";
  const effectiveSheet: MobileSheetMode = mobileTradeSheetOpen
    ? "ticket"
    : sheetMode;

  const currency = activeAccount?.currency ?? "USD";
  const minAmount = selectedAsset ? Number(selectedAsset.min_trade_amount) : 1;
  const maxAmount = selectedAsset ? Number(selectedAsset.max_trade_amount) : 1000;
  const availableBalance =
    activeAccount && activeAccount.account_type === "DEMO"
      ? Number(activeAccount.balance)
      : null;

  const closeSheets = () => {
    setSheetMode("none");
    setMobileTradeSheetOpen(false);
  };

  return (
    <>
      {/* Sticky mobile trading bar with visible balance, payout, amount, expiry, and CALL/PUT */}
      <div
        aria-label="Mobile quick trading controls"
        className="fixed inset-x-0 bottom-0 z-30 border-t border-[#292929] bg-[#0B0B0B]/95 px-2.5 py-2 backdrop-blur-md md:hidden"
      >
        {/* Top strip: Balance + Asset + Payout */}
        <div className="mb-1.5 flex items-center justify-between text-[11px]">
          <button
            type="button"
            onClick={() => setMobileAssetDrawerOpen(true)}
            className="inline-flex items-center gap-1 rounded border border-[#292929] bg-[#141414] px-2 py-0.5 font-mono font-semibold text-white"
          >
            <ListFilter className="h-3 w-3 text-gold" />
            <span>{selectedAsset ? selectedAsset.symbol : "Assets"}</span>
            {selectedAsset?.payout_percentage && (
              <span className="text-champagne">
                {Number(selectedAsset.payout_percentage).toFixed(0)}%
              </span>
            )}
          </button>

          <span className="font-mono text-zinc-300">
            {panelAccountMode === "REAL"
              ? "REAL (Locked)"
              : activeAccount
              ? `${formatMoney(activeAccount.balance)} ${currency}`
              : "No Demo Account"}
          </span>
        </div>

        {/* Bottom controls: Amount sheet, Expiry sheet, CALL, PUT, Ticket */}
        <div className="grid grid-cols-5 gap-1.5">
          <button
            type="button"
            onClick={() => setSheetMode("amount")}
            aria-label="Select mobile trade amount"
            className="flex flex-col items-center justify-center rounded-lg border border-[#292929] bg-[#141414] px-1 py-1.5 text-[10px] text-zinc-200"
          >
            <DollarSign className="h-3 w-3 text-gold" />
            <span className="font-mono font-bold">{tradeAmount || "0"}</span>
          </button>

          <button
            type="button"
            onClick={() => setSheetMode("expiry")}
            aria-label="Select mobile trade expiry"
            className="flex flex-col items-center justify-center rounded-lg border border-[#292929] bg-[#141414] px-1 py-1.5 text-[10px] text-zinc-200"
          >
            <Clock className="h-3 w-3 text-gold" />
            <span className="font-mono font-bold">{formatExpiryLabel(expirySeconds)}</span>
          </button>

          <button
            type="button"
            disabled={!selectedAsset || panelAccountMode === "REAL"}
            onClick={() => setSheetMode("ticket")}
            aria-label="Mobile CALL action"
            className="inline-flex items-center justify-center gap-1 rounded-lg bg-[#20C997] py-2 text-xs font-bold text-[#050505] disabled:opacity-45"
          >
            <ArrowUp className="h-3.5 w-3.5 stroke-[2.5]" />
            <span>CALL</span>
          </button>

          <button
            type="button"
            disabled={!selectedAsset || panelAccountMode === "REAL"}
            onClick={() => setSheetMode("ticket")}
            aria-label="Mobile PUT action"
            className="inline-flex items-center justify-center gap-1 rounded-lg bg-[#F05D5E] py-2 text-xs font-bold text-white disabled:opacity-45"
          >
            <ArrowDown className="h-3.5 w-3.5 stroke-[2.5]" />
            <span>PUT</span>
          </button>

          <button
            type="button"
            onClick={() => setMobileTradeSheetOpen(true)}
            aria-label="Open mobile trade ticket"
            className="flex flex-col items-center justify-center rounded-lg border border-gold/40 bg-gold/15 px-1 py-1.5 text-[10px] font-semibold text-champagne"
          >
            <Sliders className="h-3 w-3" />
            <span>Ticket</span>
          </button>
        </div>
      </div>

      {/* Bottom Sheet for Amount, Expiry, or Full Trading Panel */}
      {isSheetOpen && (
        <div
          className="fixed inset-0 z-50 flex flex-col justify-end md:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Mobile trading bottom sheet"
        >
          <div className="fixed inset-0 bg-black/75" onClick={closeSheets} />
          <div className="relative z-10 max-h-[88vh] overflow-y-auto rounded-t-2xl border-t border-[#292929] bg-[#101010]">
            <div className="flex items-center justify-between border-b border-[#242424] px-4 py-3">
              <span className="text-xs font-semibold uppercase tracking-wider text-white">
                {effectiveSheet === "amount"
                  ? "Select Trade Amount"
                  : effectiveSheet === "expiry"
                  ? "Select Expiry Duration"
                  : "Order Configuration"}
              </span>
              <button
                type="button"
                onClick={closeSheets}
                aria-label="Close mobile trade sheet"
                className="rounded p-1 text-zinc-400 hover:bg-[#1E1E1E] hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {effectiveSheet === "amount" && (
              <div className="p-4">
                <TradeAmountInput
                  value={tradeAmount}
                  currency={currency}
                  minAmount={minAmount}
                  maxAmount={maxAmount}
                  availableBalance={availableBalance}
                  accountMode={panelAccountMode}
                  onChange={setTradeAmount}
                />
                <button
                  type="button"
                  onClick={closeSheets}
                  className="mt-4 w-full rounded-xl bg-gradient-to-r from-gold to-champagne py-2.5 text-xs font-bold uppercase tracking-wider text-[#050505]"
                >
                  Apply Amount
                </button>
              </div>
            )}

            {effectiveSheet === "expiry" && (
              <div className="p-4">
                <ExpirySelector
                  supportedOptions={selectedAsset?.supported_expiry_options ?? []}
                  value={expirySeconds}
                  onChange={(sec) => {
                    setExpirySeconds(sec);
                    closeSheets();
                  }}
                />
              </div>
            )}

            {effectiveSheet === "ticket" && (
              <TradingPanel
                asset={selectedAsset}
                connectionStatus={connectionStatus}
              />
            )}
          </div>
        </div>
      )}
    </>
  );
}
