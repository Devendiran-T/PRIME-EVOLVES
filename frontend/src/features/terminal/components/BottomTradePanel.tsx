import { useQuery } from "@tanstack/react-query";
import { motion, useReducedMotion } from "framer-motion";
import { ChevronDown, ChevronUp, RefreshCw, Search } from "lucide-react";
import { useMemo, useState } from "react";
import { providerService } from "../../../services/providerService";
import { tradeService, type TradeRecord } from "../../../services/tradeService";
import { useAuthStore } from "../../../stores/useAuthStore";
import type { Asset } from "../../../types/market";
import { useAssetQuote } from "../hooks/useTerminalData";
import { useTerminalStore } from "../stores/useTerminalStore";
import type { BottomPanelTab } from "../types/terminal";
import { formatMoney } from "../utils/payout";
import { OpenTradesTable } from "./OpenTradesTable";
import { TradeDetailModal } from "./TradeDetailModal";
import { TradeHistoryTable } from "./TradeHistoryTable";

interface BottomTradePanelProps {
  selectedAsset: Asset | null;
  onRefresh: () => void;
}

const TABS: { id: BottomPanelTab; label: string }[] = [
  { id: "open_trades", label: "Open Trades" },
  { id: "results", label: "Closed Trades" },
  { id: "trade_history", label: "Trade History" },
  { id: "account_activity", label: "Account & Ledger" },
  { id: "market_info", label: "Market Info & Calendar" },
];

export function BottomTradePanel({
  selectedAsset,
  onRefresh,
}: BottomTradePanelProps) {
  const prefersReducedMotion = useReducedMotion();
  const activeAccount = useAuthStore((s) => s.activeAccount);
  const { bottomTab, bottomExpanded, setBottomTab, setBottomExpanded } =
    useTerminalStore();
  const [historyFilter, setHistoryFilter] = useState<string>("ALL");
  const [categoryFilter, setCategoryFilter] = useState<string>("ALL");
  const [historySearch, setHistorySearch] = useState<string>("");
  const [selectedTrade, setSelectedTrade] = useState<TradeRecord | null>(null);

  const quoteQuery = useAssetQuote(
    selectedAsset?.id ?? null,
    selectedAsset?.market_type
  );

  const openTradesQuery = useQuery({
    queryKey: ["open-trades"],
    queryFn: () => tradeService.listOpenTrades(),
    refetchInterval: 5000,
    retry: false,
  });

  const historyQuery = useQuery({
    queryKey: ["trade-history"],
    queryFn: () => tradeService.listTradeHistory(),
    refetchInterval: 10000,
    retry: false,
  });

  const demoAccountQuery = useQuery({
    queryKey: ["demo-account-detail"],
    queryFn: () => tradeService.getDemoAccount(),
    enabled: bottomExpanded && bottomTab === "account_activity",
    retry: false,
  });

  const demoLedgerQuery = useQuery({
    queryKey: ["demo-ledger"],
    queryFn: () => tradeService.getDemoLedger(25, 0),
    enabled: bottomExpanded && bottomTab === "account_activity",
    retry: false,
  });

  const authSafeguardsQuery = useQuery({
    queryKey: ["execution-authorization"],
    queryFn: () => providerService.getAuthorizationSafeguards(),
    enabled: bottomExpanded && bottomTab === "market_info",
    retry: false,
  });

  const providerListQuery = useQuery({
    queryKey: ["providers-list"],
    queryFn: () => providerService.listProviders(),
    enabled: bottomExpanded && bottomTab === "market_info",
    retry: false,
  });

  const openTrades = openTradesQuery.data?.items ?? [];
  const historyTrades = historyQuery.data?.items ?? [];

  const livePricesByAssetKey = useMemo(() => {
    const map: Record<string, string | null> = {};
    if (selectedAsset && quoteQuery.data?.price) {
      map[`${selectedAsset.id}:${selectedAsset.market_type}`] =
        quoteQuery.data.price;
    }
    return map;
  }, [selectedAsset, quoteQuery.data]);

  const wins = historyTrades.filter((t) => t.result === "WIN").length;
  const losses = historyTrades.filter((t) => t.result === "LOSS").length;
  const draws = historyTrades.filter((t) => t.result === "DRAW").length;
  const totalTrades = historyTrades.length;
  const winRate =
    totalTrades > 0 ? ((wins / totalTrades) * 100).toFixed(1) : "0.0";
  const avgAmount =
    totalTrades > 0
      ? (
          historyTrades.reduce((acc, t) => acc + Number(t.amount), 0) /
          totalTrades
        ).toFixed(2)
      : "0.00";
  const totalProfit = historyTrades
    .filter((t) => t.profit_loss !== null && Number(t.profit_loss) > 0)
    .reduce((acc, t) => acc + Number(t.profit_loss), 0);
  const totalLoss = historyTrades
    .filter((t) => t.profit_loss !== null && Number(t.profit_loss) < 0)
    .reduce((acc, t) => acc + Math.abs(Number(t.profit_loss)), 0);
  const netPnl = totalProfit - totalLoss;

  const filteredHistory = useMemo(() => {
    return historyTrades.filter((t) => {
      if (historyFilter === "WIN" && t.result !== "WIN") return false;
      if (historyFilter === "LOSS" && t.result !== "LOSS") return false;
      if (historyFilter === "REFUNDED" && t.result !== "DRAW") return false;
      if (historyFilter === "LIVE" && t.market_type !== "LIVE") return false;
      if (historyFilter === "OTC" && t.market_type !== "OTC") return false;
      if (
        categoryFilter !== "ALL" &&
        (t.asset_category ?? "").toUpperCase() !== categoryFilter
      ) {
        return false;
      }
      if (historySearch.trim()) {
        const q = historySearch.trim().toLowerCase();
        const matchSymbol = (t.asset_symbol ?? "").toLowerCase().includes(q);
        const matchId = t.public_trade_id.toLowerCase().includes(q);
        if (!matchSymbol && !matchId) return false;
      }
      return true;
    });
  }, [historyTrades, historyFilter, categoryFilter, historySearch]);

  const demoAcc = demoAccountQuery.data;
  const ledgerItems = demoLedgerQuery.data?.items ?? [];

  return (
    <section
      aria-label="Bottom trading information panel"
      className="border-t border-[#292929] bg-[#0B0B0B]"
    >
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#292929] px-3 py-1.5">
        <div role="tablist" className="flex flex-wrap items-center gap-1">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              type="button"
              role="tab"
              aria-selected={bottomTab === tab.id}
              onClick={() => setBottomTab(tab.id)}
              className={`relative rounded-lg px-2.5 py-1 text-xs font-medium transition-colors ${
                bottomTab === tab.id
                  ? "border border-gold/30 bg-gold/10 text-champagne"
                  : "text-[#A3A3A3] hover:bg-[#151515] hover:text-white"
              }`}
            >
              {tab.label}
              {tab.id === "open_trades" && openTrades.length > 0 && (
                <span className="ml-1.5 rounded bg-gold/20 px-1.5 font-mono text-[10px] text-champagne">
                  {openTrades.length}
                </span>
              )}
              {bottomTab === tab.id && !prefersReducedMotion && (
                <motion.span
                  layoutId="bottom-panel-tab-underline"
                  className="absolute inset-x-2 -bottom-[1px] h-[2px] rounded-full bg-gradient-to-r from-gold to-champagne"
                  transition={{ type: "spring", stiffness: 420, damping: 32 }}
                />
              )}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => {
              onRefresh();
              openTradesQuery.refetch();
              historyQuery.refetch();
              if (bottomTab === "account_activity") {
                demoAccountQuery.refetch();
                demoLedgerQuery.refetch();
              }
            }}
            aria-label="Refresh terminal data"
            className="rounded p-1 text-slate-400 hover:bg-elevated hover:text-white"
          >
            <RefreshCw className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            onClick={() => setBottomExpanded(!bottomExpanded)}
            aria-label={
              bottomExpanded ? "Collapse bottom panel" : "Expand bottom panel"
            }
            className="rounded p-1 text-slate-400 hover:bg-elevated hover:text-white"
          >
            {bottomExpanded ? (
              <ChevronDown className="h-4 w-4" />
            ) : (
              <ChevronUp className="h-4 w-4" />
            )}
          </button>
        </div>
      </div>

      {bottomExpanded && (
        <div className="max-h-60 overflow-y-auto px-4 py-3">
          {bottomTab === "open_trades" && (
            <OpenTradesTable
              trades={openTrades}
              livePricesByAssetKey={livePricesByAssetKey}
              onSelectTrade={setSelectedTrade}
            />
          )}

          {bottomTab === "trade_history" && (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-1.5">
                  {["ALL", "WIN", "LOSS", "REFUNDED", "LIVE", "OTC"].map((f) => (
                    <button
                      key={f}
                      type="button"
                      onClick={() => setHistoryFilter(f)}
                      className={`rounded-full px-2.5 py-0.5 text-[11px] font-semibold transition ${
                        historyFilter === f
                          ? "bg-gold text-black"
                          : "border border-[#292929] bg-[#151515] text-[#A3A3A3] hover:text-white"
                      }`}
                    >
                      {f}
                    </button>
                  ))}
                  <select
                    aria-label="Filter history by asset category"
                    value={categoryFilter}
                    onChange={(e) => setCategoryFilter(e.target.value)}
                    className="rounded-lg border border-[#292929] bg-[#151515] px-2 py-0.5 text-[11px] text-zinc-200 focus:border-gold focus:outline-none"
                  >
                    <option value="ALL">All Categories</option>
                    <option value="FOREX">Forex</option>
                    <option value="CRYPTO">Crypto</option>
                    <option value="COMMODITIES">Commodities</option>
                    <option value="STOCKS">Stocks</option>
                    <option value="INDICES">Indices</option>
                  </select>
                </div>

                <div className="relative">
                  <Search className="pointer-events-none absolute left-2.5 top-1.5 h-3.5 w-3.5 text-zinc-500" />
                  <input
                    type="text"
                    value={historySearch}
                    onChange={(e) => setHistorySearch(e.target.value)}
                    placeholder="Search symbol or Trade ID..."
                    className="rounded-lg border border-[#292929] bg-[#151515] py-1 pl-8 pr-2.5 text-[11px] text-white placeholder:text-zinc-500 focus:border-gold focus:outline-none"
                  />
                </div>
              </div>
              <TradeHistoryTable
                trades={filteredHistory}
                onSelectTrade={setSelectedTrade}
              />
            </div>
          )}

          {bottomTab === "results" && (
            <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-4 lg:grid-cols-7">
              {[
                ["Total Trades", String(totalTrades)],
                ["Winning Trades", String(wins)],
                ["Losing Trades", String(losses)],
                ["Refunded (Draw)", String(draws)],
                ["Win Rate", `${winRate}%`],
                ["Avg Stake", avgAmount],
                ["Net Demo P&L", `${netPnl >= 0 ? "+" : ""}${netPnl.toFixed(2)}`],
              ].map(([label, val]) => (
                <div
                  key={label}
                  className="rounded-xl border border-[#292929] bg-[#151515] p-3"
                >
                  <p className="text-[11px] text-[#A3A3A3]">{label}</p>
                  <p className="mt-1 font-mono text-sm font-semibold text-white">
                    {val}
                  </p>
                </div>
              ))}
            </div>
          )}

          {bottomTab === "account_activity" && (
            <div className="space-y-3 text-xs">
              {demoAcc ? (
                <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-5">
                  {[
                    [
                      "Available Virtual Balance",
                      `${formatMoney(demoAcc.available_balance)} ${demoAcc.currency}`,
                    ],
                    [
                      "Reserved in Open Trades",
                      `${formatMoney(demoAcc.reserved_balance)} ${demoAcc.currency}`,
                    ],
                    [
                      "Total Demo Value",
                      `${formatMoney(demoAcc.total_balance)} ${demoAcc.currency}`,
                    ],
                    ["Open Trades", String(demoAcc.open_trade_count)],
                    ["Completed Trades", String(demoAcc.completed_trade_count)],
                  ].map(([lbl, val]) => (
                    <div
                      key={lbl}
                      className="rounded-lg border border-[#242424] bg-[#151515] p-2.5"
                    >
                      <p className="text-[10px] text-zinc-400">{lbl}</p>
                      <p className="mt-0.5 font-mono font-semibold text-white">
                        {val}
                      </p>
                    </div>
                  ))}
                </div>
              ) : activeAccount ? (
                <p className="text-slate-400">
                  Active account{" "}
                  <span className="font-mono text-white">
                    {activeAccount.account_number}
                  </span>{" "}
                  ({activeAccount.account_type}) balance:{" "}
                  <span className="font-mono text-white">
                    {Number(activeAccount.balance).toFixed(2)}{" "}
                    {activeAccount.currency}
                  </span>
                  .
                </p>
              ) : (
                <p className="text-slate-400">
                  No active demo account activity recorded yet.
                </p>
              )}

              {ledgerItems.length > 0 && (
                <div className="overflow-x-auto rounded-lg border border-[#242424]">
                  <table className="w-full text-left text-[11px]">
                    <thead>
                      <tr className="border-b border-[#242424] bg-[#121212] text-zinc-500">
                        <th className="px-2.5 py-1.5 font-medium">Type</th>
                        <th className="px-2.5 py-1.5 font-medium">Amount</th>
                        <th className="px-2.5 py-1.5 font-medium">Balance</th>
                        <th className="px-2.5 py-1.5 font-medium">Reference</th>
                        <th className="px-2.5 py-1.5 font-medium">Time</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#1E1E1E]">
                      {ledgerItems.map((entry) => (
                        <tr key={entry.id}>
                          <td className="px-2.5 py-1.5 font-mono text-champagne">
                            {entry.display_type}
                          </td>
                          <td
                            className={`px-2.5 py-1.5 font-mono font-semibold ${
                              Number(entry.amount) >= 0
                                ? "text-[#20C997]"
                                : "text-[#F05D5E]"
                            }`}
                          >
                            {Number(entry.amount) >= 0 ? "+" : ""}
                            {Number(entry.amount).toFixed(2)}
                          </td>
                          <td className="px-2.5 py-1.5 font-mono text-zinc-300">
                            {Number(entry.balance_before).toFixed(2)} →{" "}
                            {Number(entry.balance_after).toFixed(2)}
                          </td>
                          <td className="px-2.5 py-1.5 font-mono text-zinc-500">
                            {entry.reference_id}
                          </td>
                          <td className="px-2.5 py-1.5 text-zinc-400">
                            {new Date(entry.created_at).toLocaleString()}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {bottomTab === "market_info" && (
            <div className="grid gap-3 text-xs sm:grid-cols-3">
              <div className="rounded-md border border-borderSubtle bg-canvas p-3">
                <p className="font-semibold text-white">
                  Economic Calendar &amp; Market News
                </p>
                <p className="mt-1 text-slate-400">
                  External economic calendar and market news integration is not
                  yet connected. Events are never fabricated.
                </p>
              </div>
              <div className="rounded-md border border-borderSubtle bg-canvas p-3">
                <p className="font-semibold text-white">
                  Selected Instrument Metadata
                </p>
                {selectedAsset ? (
                  <p className="mt-1 text-slate-400">
                    {selectedAsset.symbol} · Precision:{" "}
                    {selectedAsset.price_precision} · Min Increment:{" "}
                    {selectedAsset.min_price_increment} · Provider:{" "}
                    {selectedAsset.primary_provider_code ?? "unassigned"}
                  </p>
                ) : (
                  <p className="mt-1 text-slate-400">No instrument selected.</p>
                )}
              </div>
              <div className="rounded-md border border-borderSubtle bg-canvas p-3">
                <p className="font-semibold text-white">
                  Provider &amp; Execution Safeguards
                </p>
                <p className="mt-1 text-slate-400">
                  Market Data Providers:{" "}
                  <span className="font-mono text-white">
                    {providerListQuery.data?.length ?? 0}
                  </span>{" "}
                  · Live Execution:{" "}
                  <span className="font-mono text-rose-300">
                    {authSafeguardsQuery.data?.live_execution_enabled
                      ? "ENABLED"
                      : "DISABLED (DEMO / PAPER ONLY)"}
                  </span>
                </p>
              </div>
            </div>
          )}
        </div>
      )}
      <TradeDetailModal
        trade={selectedTrade}
        onClose={() => setSelectedTrade(null)}
      />
    </section>
  );
}
