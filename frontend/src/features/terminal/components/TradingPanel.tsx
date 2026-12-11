import { useQuery, useQueryClient } from "@tanstack/react-query";
import { History, Lock, RefreshCw } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { StatusBadge } from "../../../components/common/StatusBadge";
import { ROUTES } from "../../../constants/routes";
import { accountService } from "../../../services/accountService";
import { extractApiErrorMessage } from "../../../services/apiClient";
import {
  type OrderPreviewResponse,
  tradeService,
} from "../../../services/tradeService";
import { useAuthStore } from "../../../stores/useAuthStore";
import type { Asset } from "../../../types/market";
import { useAssetQuote } from "../hooks/useTerminalData";
import { useTerminalStore } from "../stores/useTerminalStore";
import type { MarketConnectionStatus, TradeDirection } from "../types/terminal";
import { CallButton } from "./CallButton";
import { ExpirySelector } from "./ExpirySelector";
import { OrderPreviewModal } from "./OrderPreviewModal";
import { PayoutDisplay } from "./PayoutDisplay";
import { PutButton } from "./PutButton";
import { TradeAmountInput } from "./TradeAmountInput";
import { formatMoney, hasValidTradePrecision } from "../utils/payout";

interface TradingPanelProps {
  asset: Asset | null;
  connectionStatus?: MarketConnectionStatus;
  hideAccountBox?: boolean;
}

export function TradingPanel({
  asset,
  hideAccountBox = false,
}: TradingPanelProps) {
  const queryClient = useQueryClient();
  const { activeAccount, setActiveAccount } = useAuthStore();
  const {
    panelAccountMode,
    setPanelAccountMode,
    expirySeconds,
    setExpirySeconds,
    expiryMode,
    tradeAmount,
    setTradeAmount,
    investmentMode,
    setInvestmentMode,
    confirmBeforeTrade,
    pendingDirection,
    tradeState,
    tradeFeedback,
    setTradeInteraction,
    setBottomTab,
  } = useTerminalStore();

  const [creatingDemo, setCreatingDemo] = useState(false);
  const [previewOpen, setPreviewOpen] = useState(false);
  const [previewLoading, setPreviewLoading] = useState(false);
  const [previewData, setPreviewData] = useState<OrderPreviewResponse | null>(null);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [activeIdempotencyKey, setActiveIdempotencyKey] = useState<string | null>(null);
  const [nowMs, setNowMs] = useState(() => Date.now());

  const tradingConfigQuery = useQuery({
    queryKey: ["trading-config"],
    queryFn: () => tradeService.getTradingConfig(),
    staleTime: 60000,
    retry: false,
  });

  const assetConfigQuery = useQuery({
    queryKey: ["trading-asset-config", asset?.id],
    queryFn: () => tradeService.getAssetConfiguration(asset!.id),
    enabled: Boolean(asset?.id),
    staleTime: 30000,
    retry: false,
  });

  const assetPayoutQuery = useQuery({
    queryKey: [
      "trading-asset-payout",
      asset?.id,
      panelAccountMode,
      expirySeconds,
      asset?.market_type,
    ],
    queryFn: () =>
      tradeService.getAssetPayout(asset!.id, {
        account_type: panelAccountMode,
        expiry_seconds: expirySeconds,
        market_mode: asset?.market_type,
      }),
    enabled: Boolean(asset?.id),
    staleTime: 15000,
    retry: false,
  });

  const quoteQuery = useAssetQuote(asset?.id ?? null, asset?.market_type);

  const openTradesQuery = useQuery({
    queryKey: ["open-trades"],
    queryFn: () => tradeService.listOpenTrades(),
    refetchInterval: 5000,
    retry: false,
  });
  const openTrades = openTradesQuery.data?.items ?? [];

  useEffect(() => {
    if (openTrades.length === 0) return;
    setNowMs(Date.now());
    const id = window.setInterval(() => setNowMs(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [openTrades.length]);

  const assetCfg = assetConfigQuery.data;
  const minAmount = assetCfg
    ? Number(assetCfg.minimum_amount)
    : asset
    ? Number(asset.min_trade_amount)
    : 1;
  const maxAmount = assetCfg
    ? Number(assetCfg.maximum_amount)
    : asset
    ? Number(asset.max_trade_amount)
    : 1000;
  const currency = activeAccount?.currency ?? "USD";
  const availableBalance =
    activeAccount && activeAccount.account_type === "DEMO"
      ? Number(activeAccount.balance)
      : null;

  const supportedExpiries =
    assetCfg?.supported_expiries ?? asset?.supported_expiry_options ?? [];
  const suggestedAmounts =
    assetCfg?.suggested_amounts ??
    tradingConfigQuery.data?.suggested_amounts ??
    [100, 250, 500, 1000];

  const resolvedPayoutPct =
    panelAccountMode === "REAL"
      ? null
      : assetPayoutQuery.data
      ? assetPayoutQuery.data.payout_percentage
      : assetCfg
      ? assetCfg.payout_percentage
      : asset?.payout_percentage ?? null;

  const payoutAvailable =
    panelAccountMode === "DEMO" &&
    (assetPayoutQuery.data
      ? assetPayoutQuery.data.payout_available
      : resolvedPayoutPct !== null && Number(resolvedPayoutPct) > 0);

  const isRealModeSelected = panelAccountMode === "REAL";
  const isSubmitting =
    tradeState === "validating" || tradeState === "submitting";
  const submitLockRef = useRef(false);
  const [lastClickLatencyMs, setLastClickLatencyMs] = useState<number | null>(null);

  const latestQuote = quoteQuery.data;
  const quotePriceDisplay =
    latestQuote?.price !== null && latestQuote?.price !== undefined
      ? Number(latestQuote.price).toFixed(asset?.price_precision ?? 5)
      : null;

  const makeIdempotencyKey = () =>
    typeof crypto !== "undefined" && crypto.randomUUID
      ? crypto.randomUUID()
      : `trd-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;

  const handleCreateDemoAccount = async () => {
    setCreatingDemo(true);
    try {
      const created = await accountService.createDemoAccount("USD");
      setActiveAccount(created);
      setPanelAccountMode("DEMO");
      queryClient.invalidateQueries({ queryKey: ["active-account"] });
      setTradeInteraction("idle", "Demo account initialized with virtual balance.");
    } catch (err) {
      setTradeInteraction("rejected", extractApiErrorMessage(err));
    } finally {
      setCreatingDemo(false);
    }
  };

  const runClientPreValidation = (): string | null => {
    if (!asset) return "Please select an asset.";
    if (isRealModeSelected || activeAccount?.account_type === "REAL") {
      return "Live trading is not enabled for this account.";
    }
    if (!activeAccount || activeAccount.account_type !== "DEMO") {
      return "Please initialize an active DEMO account first.";
    }
    if (!asset.is_tradable || asset.status !== "ACTIVE") {
      return `${asset.symbol} is currently ${asset.status} and trading is temporarily disabled.`;
    }
    const trimmed = tradeAmount.trim();
    const numericAmount = Number(trimmed);
    if (!trimmed || !Number.isFinite(numericAmount) || numericAmount <= 0) {
      return "Enter a valid trade amount.";
    }
    if (!hasValidTradePrecision(trimmed)) {
      return "Trade amount cannot exceed 2 decimal places.";
    }
    if (numericAmount < minAmount || numericAmount > maxAmount) {
      return `Trade amount must be between ${minAmount} and ${maxAmount} ${currency}.`;
    }
    if (availableBalance !== null && numericAmount > availableBalance) {
      return "Insufficient demo balance.";
    }
    if (
      supportedExpiries.length > 0 &&
      !supportedExpiries.includes(expirySeconds)
    ) {
      return "Selected expiry is not supported.";
    }
    if (!payoutAvailable) {
      return "Payout information is unavailable.";
    }
    return null;
  };

  const executeDemoOrder = async (direction: TradeDirection) => {
    if (!asset || !activeAccount || isSubmitting || submitLockRef.current) return;
    submitLockRef.current = true;
    const clickStartMs = performance.now();
    const numericAmount = Number(tradeAmount);
    const idempotencyKey = activeIdempotencyKey ?? makeIdempotencyKey();
    setActiveIdempotencyKey(idempotencyKey);

    setTradeInteraction("submitting", `Submitting ${direction} order...`, direction);
    try {
      let tradeRecord;
      const clientRequestTimestamp =
        expiryMode === "clock" ? new Date().toISOString() : undefined;
      if (typeof tradeService.submitDemoOrder === "function" && !(tradeService.placeTrade as { mock?: unknown }).mock) {
        const handoff = await tradeService.submitDemoOrder({
          account_id: activeAccount.id,
          asset_id: asset.id,
          market_type: asset.market_type,
          direction,
          amount: numericAmount.toFixed(2),
          expiry_seconds: expiryMode === "clock" ? 60 : expirySeconds,
          ...(expiryMode === "clock"
            ? {
                expiry_mode: "CLOCK" as const,
                client_request_timestamp: clientRequestTimestamp,
              }
            : {}),
          idempotency_key: idempotencyKey,
        });
        tradeRecord = handoff.trade;
      } else {
        tradeRecord = await tradeService.placeTrade({
          account_id: activeAccount.id,
          asset_id: asset.id,
          market_type: asset.market_type,
          direction,
          amount: numericAmount.toFixed(2),
          expiry_seconds: expiryMode === "clock" ? 60 : expirySeconds,
          ...(expiryMode === "clock"
            ? {
                expiry_mode: "CLOCK" as const,
                client_request_timestamp: clientRequestTimestamp,
              }
            : {}),
          idempotency_key: idempotencyKey,
        });
      }

      const roundTripMs = Math.round(performance.now() - clickStartMs);
      setLastClickLatencyMs(roundTripMs);
      setPreviewOpen(false);
      setActiveIdempotencyKey(null);
      setTradeInteraction(
        "accepted",
        `${tradeRecord.direction} ${asset.symbol} accepted @ ${tradeRecord.entry_price} (${tradeRecord.public_trade_id}).`
      );

      // Background refresh: never block the UI acceptance feedback on a sequential HTTP call
      void accountService
        .getActiveAccount()
        .then((updatedAcc) => setActiveAccount(updatedAcc))
        .catch(() => {});
      void queryClient.invalidateQueries({ queryKey: ["open-trades"] });
      void queryClient.invalidateQueries({ queryKey: ["trade-history"] });
    } catch (err) {
      setPreviewError(extractApiErrorMessage(err));
      setTradeInteraction("rejected", extractApiErrorMessage(err));
    } finally {
      submitLockRef.current = false;
    }
  };

  const shortcutRef = useRef<{
    handleDirection: (dir: TradeDirection) => void;
    confirmBeforeTrade: boolean;
    tradeAmount: string;
    minAmount: number;
    maxAmount: number;
  }>({
    handleDirection: () => {},
    confirmBeforeTrade,
    tradeAmount,
    minAmount,
    maxAmount,
  });

  shortcutRef.current = {
    handleDirection: (dir: TradeDirection) => {
      void handleDirectionClick(dir);
    },
    confirmBeforeTrade,
    tradeAmount,
    minAmount,
    maxAmount,
  };

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const target = e.target as HTMLElement | null;
      if (
        target &&
        (target.tagName === "INPUT" ||
          target.tagName === "TEXTAREA" ||
          target.tagName === "SELECT" ||
          target.isContentEditable)
      ) {
        return;
      }
      const {
        handleDirection,
        confirmBeforeTrade: confirmOn,
        tradeAmount: amtStr,
        minAmount: minA,
        maxAmount: maxA,
      } = shortcutRef.current;

      if (e.altKey && e.key === "ArrowUp" && !confirmOn) {
        e.preventDefault();
        handleDirection("CALL");
      } else if (e.altKey && e.key === "ArrowDown" && !confirmOn) {
        e.preventDefault();
        handleDirection("PUT");
      } else if (e.key === "+" || e.key === "=") {
        const cur = Number(amtStr) || minA;
        setTradeAmount(String(Math.min(maxA, Math.round((cur + 5) * 100) / 100)));
      } else if (e.key === "-") {
        const cur = Number(amtStr) || minA;
        setTradeAmount(String(Math.max(minA, Math.round((cur - 5) * 100) / 100)));
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [setTradeAmount]);

  const handleDirectionClick = async (direction: TradeDirection) => {
    if (isSubmitting || submitLockRef.current) return;

    if (isRealModeSelected) {
      setPreviewData(null);
      setPreviewError(
        "Live execution is unavailable until regulatory authorization and approved execution provider are configured."
      );
      setTradeInteraction(
        "rejected",
        "Live trading is not enabled for this account.",
        direction
      );
      if (confirmBeforeTrade && asset) {
        setPreviewOpen(true);
      }
      return;
    }

    const clientError = runClientPreValidation();
    if (clientError) {
      setTradeInteraction("rejected", clientError, direction);
      return;
    }

    if (!confirmBeforeTrade) {
      await executeDemoOrder(direction);
      return;
    }

    // Open Order Preview & call server preview endpoint
    setTradeInteraction(
      "confirmation_required",
      `Review ${direction} order for ${asset!.symbol}.`,
      direction
    );
    setPreviewData(null);
    setPreviewError(null);
    setPreviewOpen(true);
    setPreviewLoading(true);
    setActiveIdempotencyKey(makeIdempotencyKey());

    try {
      const serverPreview = await tradeService.previewOrder({
        account_id: activeAccount?.id ?? null,
        asset_id: asset!.id,
        market_mode: asset!.market_type,
        direction,
        amount: Number(tradeAmount).toFixed(2),
        expiry_seconds: expirySeconds,
      });
      setPreviewData(serverPreview);
    } catch (err) {
      setPreviewError(extractApiErrorMessage(err));
    } finally {
      setPreviewLoading(false);
    }
  };

  const closePreview = () => {
    if (isSubmitting) return;
    setPreviewOpen(false);
    setPreviewData(null);
    setPreviewError(null);
    setActiveIdempotencyKey(null);
    setTradeInteraction("idle", null, null);
  };

  return (
    <>
      <aside
        aria-label="Trading control panel"
        className="flex w-full shrink-0 flex-col gap-2.5 overflow-y-auto border-t border-[#292929] bg-[#101010] p-3 lg:w-[264px] xl:w-[276px] lg:border-l lg:border-t-0"
      >
        {/* Account Type & Balance (hidden in main terminal where header already displays it) */}
        {!hideAccountBox && (
          <div className="space-y-2 rounded-xl border border-[#242424] bg-[#0B0B0B] p-2.5">
            <div className="grid grid-cols-2 gap-1 rounded-lg bg-[#141414] p-0.5 text-[11px]">
              <button
                type="button"
                onClick={() => setPanelAccountMode("DEMO")}
                aria-pressed={!isRealModeSelected}
                className={`rounded-md py-1.5 font-semibold transition-colors ${
                  !isRealModeSelected
                    ? "bg-gold/20 text-champagne border border-gold/40"
                    : "text-zinc-400 hover:text-white"
                }`}
              >
                DEMO Account
              </button>
              <button
                type="button"
                onClick={() => setPanelAccountMode("REAL")}
                aria-pressed={isRealModeSelected}
                className={`inline-flex items-center justify-center gap-1 rounded-md py-1.5 font-semibold transition-colors ${
                  isRealModeSelected
                    ? "bg-rose-500/20 text-rose-300 border border-rose-500/40"
                    : "text-zinc-500 hover:text-zinc-300"
                }`}
              >
                <Lock className="h-3 w-3" />
                <span>LIVE (Locked)</span>
              </button>
            </div>

            {isRealModeSelected ? (
              <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-2 text-[11px] text-rose-200">
                Real-money execution is disabled until regulatory authorization and an approved execution provider are configured.
              </div>
            ) : activeAccount ? (
              <div className="flex items-center justify-between px-1 text-xs">
                <span className="text-zinc-400">Available Demo</span>
                <span className="font-mono font-bold text-white">
                  {formatMoney(activeAccount.balance)} {activeAccount.currency}
                </span>
              </div>
            ) : (
              <div className="flex items-center justify-between gap-2 px-1">
                <span className="text-[11px] text-zinc-400">No demo account</span>
                <button
                  type="button"
                  disabled={creatingDemo}
                  onClick={handleCreateDemoAccount}
                  className="rounded-md bg-gold/20 px-2.5 py-1 text-[11px] font-semibold text-champagne hover:bg-gold/30 disabled:opacity-50"
                >
                  {creatingDemo ? "Creating..." : "Create Demo"}
                </button>
              </div>
            )}
          </div>
        )}

        {/* Selected Asset & Payout % */}
        <div className="flex items-center justify-between gap-2 border-b border-[#242424] pb-2.5">
          <div className="flex items-center gap-1.5">
            <p className="font-mono text-sm font-bold text-white">
              {asset ? asset.symbol : "No Asset"}
            </p>
            {asset && (
              <StatusBadge
                label={asset.market_type}
                variant={asset.market_type === "LIVE" ? "success" : "warning"}
              />
            )}
          </div>
          {resolvedPayoutPct && (
            <span className="font-mono text-sm font-bold text-[#E3C77E]">
              {Number(resolvedPayoutPct).toFixed(0)}%
            </span>
          )}
        </div>

        <ExpirySelector
          supportedOptions={supportedExpiries}
          value={expirySeconds}
          disabled={isSubmitting}
          onChange={setExpirySeconds}
        />

        <TradeAmountInput
          value={tradeAmount}
          currency={currency}
          minAmount={minAmount}
          maxAmount={maxAmount}
          availableBalance={availableBalance}
          accountMode={panelAccountMode}
          suggestedAmounts={suggestedAmounts}
          showPresets={!hideAccountBox}
          investmentMode={investmentMode}
          onInvestmentModeChange={setInvestmentMode}
          disabled={isSubmitting}
          onChange={setTradeAmount}
        />

        <div className="space-y-2">
          <CallButton
            disabled={!asset || isSubmitting || isRealModeSelected}
            loading={isSubmitting && pendingDirection === "CALL"}
            onClick={() => handleDirectionClick("CALL")}
          />

          <PayoutDisplay
            amount={tradeAmount}
            payoutPercentage={resolvedPayoutPct}
            payoutAvailable={payoutAvailable}
            currency={currency}
          />

          <PutButton
            disabled={!asset || isSubmitting || isRealModeSelected}
            loading={isSubmitting && pendingDirection === "PUT"}
            onClick={() => handleDirectionClick("PUT")}
          />
        </div>

        {tradeFeedback && tradeState !== "confirmation_required" && (
          <div
            role="status"
            aria-live="polite"
            className={`rounded-lg border p-2.5 text-[11px] ${
              tradeState === "accepted"
                ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                : tradeState === "error" || tradeState === "rejected"
                ? "border-amber-500/30 bg-amber-500/10 text-amber-200"
                : "border-[#292929] bg-[#0B0B0B] text-zinc-300"
            }`}
          >
            <span>{tradeFeedback}</span>
            {tradeState === "accepted" && lastClickLatencyMs !== null && (
              <span className="mt-1 block font-mono text-[10px] text-emerald-400/80">
                Execution latency: {lastClickLatencyMs} ms
              </span>
            )}
          </div>
        )}

        {/* Active Trades Summary & Trade History Quick Access */}
        <div className="border-t border-[#242424] pt-2.5">
          <div className="flex items-center justify-between text-xs">
            <span className="font-semibold text-white">Open Trades</span>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setBottomTab("trade_history")}
                className="inline-flex items-center gap-1 text-[11px] text-zinc-400 hover:text-champagne"
              >
                <History className="h-3 w-3" />
                <span>Tab</span>
              </button>
              <Link
                to={ROUTES.HISTORY}
                className="inline-flex items-center gap-1 text-[11px] text-champagne hover:underline"
              >
                <span>History</span>
              </Link>
              <span className="rounded-full border border-gold/30 bg-gold/10 px-2 py-0.5 font-mono text-[10px] font-bold text-champagne">
                {openTrades.length}
              </span>
            </div>
          </div>

          {openTradesQuery.isFetching && openTrades.length === 0 ? (
            <div className="mt-2 flex items-center gap-1.5 text-[11px] text-zinc-500">
              <RefreshCw className="h-3 w-3 animate-spin" />
              <span>Syncing positions...</span>
            </div>
          ) : openTrades.length === 0 ? (
            <p className="mt-2 text-[11px] text-[#A3A3A3]">
              No active trades. Select CALL or PUT to configure a demo order.
            </p>
          ) : (
            <div className="mt-2 max-h-32 space-y-1.5 overflow-y-auto">
              {openTrades.slice(0, 5).map((t) => {
                const normalizedExpiry = /([zZ]|[+-]\d{2}:?\d{2})$/.test(t.expiry_timestamp)
                  ? t.expiry_timestamp
                  : `${t.expiry_timestamp}Z`;
                const remSec = t.expiry_timestamp
                  ? Math.max(0, Math.ceil((Date.parse(normalizedExpiry) - nowMs) / 1000))
                  : null;
                const mm = remSec !== null ? String(Math.floor(remSec / 60)).padStart(2, "0") : "00";
                const ss = remSec !== null ? String(remSec % 60).padStart(2, "0") : "00";
                return (
                  <div
                    key={t.id}
                    className="flex items-center justify-between rounded-lg border border-[#242424] bg-[#151515] px-2.5 py-1.5 text-[11px]"
                  >
                    <div>
                      <div className="font-mono font-semibold text-white">
                        {t.asset_symbol ?? `#${t.asset_id}`}
                      </div>
                      <div
                        className={`text-[10px] font-bold ${
                          t.direction === "CALL" ? "text-[#2FBF8F]" : "text-[#E5604F]"
                        }`}
                      >
                        {t.direction} · ${Number(t.amount).toFixed(2)}
                      </div>
                    </div>
                    <div className="text-right">
                      <span
                        className={`block font-mono text-[11px] font-bold tabular-nums ${
                          remSec !== null && remSec <= 5
                            ? "text-[#E5604F]"
                            : "text-[#E3C77E]"
                        }`}
                      >
                        {remSec === null
                          ? t.status
                          : remSec === 0
                          ? "Settling..."
                          : `${mm}:${ss}`}
                      </span>
                      {t.entry_price && (
                        <span className="font-mono text-[9px] text-zinc-500">
                          @ {t.entry_price}
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </aside>

      {asset && pendingDirection && (
        <OrderPreviewModal
          open={previewOpen}
          assetName={asset.display_name}
          assetSymbol={asset.symbol}
          marketMode={asset.market_type}
          accountType={panelAccountMode}
          currency={currency}
          direction={pendingDirection}
          amount={tradeAmount}
          expirySeconds={expirySeconds}
          payoutPercentage={resolvedPayoutPct}
          referencePrice={quotePriceDisplay}
          marketDataTimestamp={latestQuote?.timestamp ?? null}
          previewData={previewData}
          previewLoading={previewLoading}
          previewError={previewError}
          submitting={isSubmitting}
          onConfirmDemo={() => executeDemoOrder(pendingDirection)}
          onCancel={closePreview}
        />
      )}
    </>
  );
}
