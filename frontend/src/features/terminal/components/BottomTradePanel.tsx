import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronUp, RefreshCw, Search } from "lucide-react";
import { useMemo, useState } from "react";
import { tradeService, type TradeRecord } from "../../../services/tradeService";
import { useAuthStore } from "../../../stores/useAuthStore";
import type { Asset } from "../../../types/market";
import { useTerminalStore } from "../stores/useTerminalStore";
import type { BottomPanelTab } from "../types/terminal";
import { OpenTradesTable } from "./OpenTradesTable";
import { TradeDetailModal } from "./TradeDetailModal";
import { TradeHistoryTable } from "./TradeHistoryTable";

interface BottomTradePanelProps {
  selectedAsset: Asset | null;
  onRefresh: () => void;
}

const TABS: { id: BottomPanelTab; label: string }[] = [
  { id: "open_trades", label: "Open Trades" },
  { id: "trade_history", label: "Trade History" },
  { id: "results", label: "Results" },
  { id: "account_activity", label: "Account Activity" },
  { id: "market_info", label: "Market Info & Calendar" },
];

export function BottomTradePanel({
  selectedAsset,
  onRefresh,
}: BottomTradePanelProps) {
  const activeAccount = useAuthStore((s) => s.activeAccount);
  const { bottomTab, bottomExpanded, setBottomTab, setBottomExpanded } =
    useTerminalStore();
  const [historyFilter, setHistoryFilter] = useState<string>("ALL");
  const [historySearch, setHistorySearch] = useState<string>("");
  const [selectedTrade, setSelectedTrade] = useState<TradeRecord | null>(null);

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

  const openTrades = openTradesQuery.data?.items ?? [];
  const historyTrades = historyQuery.data?.items ?? [];

  const wins = historyTrades.filter((t) => t.result === "WIN").length;
  const losses = historyTrades.filter((t) => t.result === "LOSS").length;
  const draws = historyTrades.filter((t) => t.result === "DRAW").length;
  const totalTrades = historyTrades.length;
  const winRate = totalTrades > 0 ? ((wins / totalTrades) * 100).toFixed(1) : "0.0";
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
      if (historyFilter === "DRAW" && t.result !== "DRAW") return false;
      if (historyFilter === "LIVE" && t.market_type !== "LIVE") return false;
      if (historyFilter === "OTC" && t.market_type !== "OTC") return false;
      if (historySearch.trim()) {
        const q = historySearch.trim().toLowerCase();
        const matchSymbol = (t.asset_symbol ?? "").toLowerCase().includes(q);
        const matchId = t.public_trade_id.toLowerCase().includes(q);
        if (!matchSymbol && !matchId) return false;
      }
      return true;
    });
  }, [historyTrades, historyFilter, historySearch]);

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
              className={`rounded-lg px-2.5 py-1 text-xs font-medium transition-colors ${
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
        <div className="max-h-52 overflow-y-auto px-4 py-3">
          {bottomTab === "open_trades" && <OpenTradesTable trades={openTrades} />}
          {bottomTab === "trade_history" && (
            <div className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap gap-1">
                  {["ALL", "WIN", "LOSS", "DRAW", "LIVE", "OTC"].map((f) => (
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
                ["Draw Trades", String(draws)],
                ["Win Rate", `${winRate}%`],
                ["Avg Amount", avgAmount],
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
            <div className="text-xs text-slate-400">
              {activeAccount ? (
                <p>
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
                <p>No active account activity recorded yet.</p>
              )}
            </div>
          )}
          {bottomTab === "market_info" && (
            <div className="grid gap-3 text-xs sm:grid-cols-2">
              <div className="rounded-md border border-borderSubtle bg-canvas p-3">
                <p className="font-semibold text-white">
                  Economic Calendar & Market News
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
