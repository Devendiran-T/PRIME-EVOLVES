import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  ArrowUpRight,
  Bell,
  Radar,
  RefreshCw,
  Search,
  Sparkles,
} from "lucide-react";
import { useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { PageHeader } from "../../components/common/PageHeader";
import { StatusBadge } from "../../components/common/StatusBadge";
import { ROUTES } from "../../constants/routes";
import {
  chartAnalysisService,
  type MarketScannerItem,
} from "../../features/terminal/services/chartAnalysisService";
import { useTerminalStore } from "../../features/terminal/stores/useTerminalStore";

const CATEGORIES = ["ALL", "FOREX", "CRYPTO", "COMMODITIES", "STOCKS", "INDICES", "OTC"] as const;
const TIMEFRAMES = ["1m", "5m", "15m", "1h"] as const;

export function MarketScannerPage() {
  const navigate = useNavigate();
  const setSelectedAssetId = useTerminalStore((s) => s.setSelectedAssetId);
  const setTimeframeStore = useTerminalStore((s) => s.setTimeframe);

  const [category, setCategory] = useState<string>("ALL");
  const [marketType, setMarketType] = useState<"ALL" | "LIVE" | "OTC">("ALL");
  const [timeframe, setTimeframe] = useState<string>("1m");
  const [search, setSearch] = useState("");
  const [refreshMs, setRefreshMs] = useState<number>(30000);
  const [selectedRow, setSelectedRow] = useState<MarketScannerItem | null>(null);
  const [alerts, setAlerts] = useState({
    bosChoch: true,
    fvgOb: true,
    volatilityExpansion: false,
  });

  const scannerQuery = useQuery({
    queryKey: ["ai-market-scanner", timeframe, category, marketType],
    queryFn: () =>
      chartAnalysisService.scanMarkets({
        timeframe,
        category: category === "ALL" ? undefined : category,
        market_type: marketType === "ALL" ? undefined : marketType,
        limit_assets: 24,
      }),
    refetchInterval: refreshMs > 0 ? refreshMs : false,
    retry: false,
  });

  const items = scannerQuery.data?.items ?? [];
  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    if (!q) return items;
    return items.filter(
      (r) =>
        r.symbol.toLowerCase().includes(q) ||
        r.display_name.toLowerCase().includes(q) ||
        r.market_condition.toLowerCase().includes(q)
    );
  }, [items, search]);

  const openInTerminal = (row: MarketScannerItem) => {
    setSelectedAssetId(row.asset_id);
    setTimeframeStore(row.timeframe);
    navigate(ROUTES.TRADE);
  };

  return (
    <div className="space-y-5">
      <PageHeader
        title="AI Market Scanner"
        subtitle="Multi-asset trend, structure, and volatility scanner using verified historical OHLC data. Analytical discovery only."
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Scanner timeframe"
              value={timeframe}
              onChange={(e) => setTimeframe(e.target.value)}
              className="rounded-lg border border-borderSubtle bg-obsidianPanel px-2.5 py-1.5 text-xs text-white focus:border-gold focus:outline-none"
            >
              {TIMEFRAMES.map((tf) => (
                <option key={tf} value={tf}>
                  TF: {tf}
                </option>
              ))}
            </select>
            <select
              aria-label="Scanner refresh interval"
              value={String(refreshMs)}
              onChange={(e) => setRefreshMs(Number(e.target.value))}
              className="rounded-lg border border-borderSubtle bg-obsidianPanel px-2.5 py-1.5 text-xs text-white focus:border-gold focus:outline-none"
            >
              <option value="0">Auto: Off</option>
              <option value="15000">Auto: 15s</option>
              <option value="30000">Auto: 30s</option>
              <option value="60000">Auto: 60s</option>
            </select>
            <button
              type="button"
              onClick={() => void scannerQuery.refetch()}
              disabled={scannerQuery.isFetching}
              className="inline-flex items-center gap-1.5 rounded-lg border border-gold/40 bg-gold/15 px-3 py-1.5 text-xs font-semibold text-champagne hover:bg-gold/25 disabled:opacity-50"
            >
              <RefreshCw
                className={`h-3.5 w-3.5 ${scannerQuery.isFetching ? "animate-spin" : ""}`}
              />
              <span>Scan Now</span>
            </button>
          </div>
        }
      />

      {/* Summary KPIs */}
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
        {[
          { label: "Total Assets", val: scannerQuery.data?.total_assets ?? "—" },
          { label: "Analyzed", val: scannerQuery.data?.analyzed_count ?? "—" },
          { label: "Bullish", val: scannerQuery.data?.bullish_count ?? "—", cls: "text-emerald-400" },
          { label: "Bearish", val: scannerQuery.data?.bearish_count ?? "—", cls: "text-rose-400" },
          { label: "Sideways", val: scannerQuery.data?.sideways_count ?? "—" },
          { label: "High Volatility", val: scannerQuery.data?.high_volatility_count ?? "—", cls: "text-champagne" },
          { label: "Structure Events", val: scannerQuery.data?.recent_events_count ?? "—" },
        ].map((k) => (
          <div
            key={k.label}
            className="pe-gold-edge-card rounded-xl p-3"
          >
            <p className="text-[10px] uppercase tracking-wider text-textSecondary">
              {k.label}
            </p>
            <p className={`mt-1 font-mono text-lg font-bold ${k.cls ?? "text-white"}`}>
              {k.val}
            </p>
          </div>
        ))}
      </div>

      {/* Filters + Alert Preferences */}
      <div className="flex flex-col gap-3 rounded-2xl border border-borderSubtle bg-obsidianCard p-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap items-center gap-1.5">
          {CATEGORIES.map((c) => (
            <button
              key={c}
              type="button"
              onClick={() => setCategory(c)}
              className={`rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition ${
                category === c
                  ? "border-gold/50 bg-gold/15 text-champagne"
                  : "border-borderSubtle bg-obsidianPanel text-textSecondary hover:text-white"
              }`}
            >
              {c}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-lg border border-borderSubtle bg-obsidian p-0.5 text-[11px]">
            {(["ALL", "LIVE", "OTC"] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setMarketType(m)}
                className={`rounded-md px-2.5 py-1 font-semibold transition ${
                  marketType === m
                    ? "bg-gold/20 text-champagne"
                    : "text-textSecondary hover:text-white"
                }`}
              >
                {m}
              </button>
            ))}
          </div>

          <div className="relative">
            <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-zinc-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter symbol or condition..."
              className="rounded-lg border border-borderSubtle bg-obsidian py-1.5 pl-8 pr-3 text-xs text-white placeholder:text-zinc-500 focus:border-gold focus:outline-none"
            />
          </div>
        </div>
      </div>

      {/* Alert Toggles */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-borderSubtle bg-obsidianPanel px-4 py-2 text-[11px] text-zinc-300">
        <div className="flex flex-wrap items-center gap-3">
          <span className="inline-flex items-center gap-1 font-semibold text-champagne">
            <Bell className="h-3.5 w-3.5" />
            Scanner Alerts:
          </span>
          {(
            [
              { key: "bosChoch", label: "BOS / CHoCH" },
              { key: "fvgOb", label: "FVG / Order Blocks" },
              { key: "volatilityExpansion", label: "Volatility Expansion" },
            ] as const
          ).map((a) => (
            <label key={a.key} className="inline-flex cursor-pointer items-center gap-1.5">
              <input
                type="checkbox"
                checked={alerts[a.key]}
                onChange={(e) =>
                  setAlerts((prev) => ({ ...prev, [a.key]: e.target.checked }))
                }
                className="accent-gold"
              />
              <span>{a.label}</span>
            </label>
          ))}
        </div>
        {scannerQuery.data?.scanned_at && (
          <span className="font-mono text-[10px] text-zinc-400">
            Last scan: {new Date(scannerQuery.data.scanned_at).toLocaleTimeString()}
          </span>
        )}
      </div>

      {/* Results Table */}
      <div className="overflow-x-auto rounded-2xl border border-borderSubtle bg-obsidianCard">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-borderSubtle bg-obsidianPanel text-[10px] uppercase tracking-wider text-textSecondary">
            <tr>
              <th className="px-3 py-2.5">Asset</th>
              <th className="px-3 py-2.5">Market</th>
              <th className="px-3 py-2.5">Major Trend</th>
              <th className="px-3 py-2.5">Minor Trend</th>
              <th className="px-3 py-2.5">Structure</th>
              <th className="px-3 py-2.5">Price Zones</th>
              <th className="px-3 py-2.5">Volatility</th>
              <th className="px-3 py-2.5">Condition</th>
              <th className="px-3 py-2.5">Confluence</th>
              <th className="px-3 py-2.5 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-borderSubtle/60">
            {scannerQuery.isLoading ? (
              <tr>
                <td colSpan={10} className="px-4 py-8 text-center text-textSecondary">
                  Scanning live instruments...
                </td>
              </tr>
            ) : filtered.length === 0 ? (
              <tr>
                <td colSpan={10} className="px-4 py-8 text-center text-textSecondary">
                  No instruments match the current scanner filters.
                </td>
              </tr>
            ) : (
              filtered.map((row) => (
                <tr
                  key={`${row.asset_id}-${row.market_type}`}
                  className="transition hover:bg-obsidianPanel/70"
                >
                  <td className="px-3 py-2.5">
                    <div className="font-mono font-bold text-white">{row.symbol}</div>
                    <div className="text-[10px] text-zinc-400">{row.display_name}</div>
                  </td>
                  <td className="px-3 py-2.5">
                    <StatusBadge
                      label={row.market_type}
                      variant={row.market_type === "LIVE" ? "success" : "warning"}
                    />
                  </td>
                  <td className="px-3 py-2.5 font-medium">
                    <span
                      className={
                        row.major_trend.includes("Bullish")
                          ? "text-emerald-400"
                          : row.major_trend.includes("Bearish")
                          ? "text-rose-400"
                          : "text-zinc-300"
                      }
                    >
                      {row.major_trend}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-zinc-300">{row.minor_trend}</td>
                  <td className="px-3 py-2.5 font-mono text-[11px] text-champagne">
                    {row.structure} ({row.smc_events_count})
                  </td>
                  <td className="px-3 py-2.5 text-[11px] text-zinc-300">{row.ict_summary}</td>
                  <td className="px-3 py-2.5 text-[11px] text-zinc-300">{row.volatility}</td>
                  <td className="px-3 py-2.5 text-[11px] text-white">{row.market_condition}</td>
                  <td className="px-3 py-2.5">
                    <StatusBadge
                      label={row.confluence}
                      variant={
                        row.confluence === "Strong Confluence"
                          ? "success"
                          : row.confluence === "Moderate Confluence"
                          ? "gold"
                          : row.confluence === "Conflicting Signals"
                          ? "warning"
                          : "neutral"
                      }
                    />
                  </td>
                  <td className="px-3 py-2.5 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => setSelectedRow(row)}
                        className="inline-flex items-center gap-1 rounded-lg border border-borderSubtle bg-obsidian px-2 py-1 text-[11px] text-zinc-200 hover:border-gold/40 hover:text-champagne"
                      >
                        <Sparkles className="h-3 w-3" />
                        <span>Explain</span>
                      </button>
                      <button
                        type="button"
                        onClick={() => openInTerminal(row)}
                        className="inline-flex items-center gap-1 rounded-lg border border-gold/40 bg-gold/15 px-2 py-1 text-[11px] font-semibold text-champagne hover:bg-gold/25"
                      >
                        <span>Chart</span>
                        <ArrowUpRight className="h-3 w-3" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Selected Asset AI Explanation Drawer */}
      {selectedRow && (
        <div className="pe-gold-edge-card rounded-2xl p-4">
          <div className="flex items-center justify-between border-b border-borderSubtle pb-2.5">
            <div className="flex items-center gap-2">
              <Radar className="h-4 w-4 text-champagne" />
              <h3 className="text-sm font-semibold text-white">
                {selectedRow.symbol} ({selectedRow.market_type} · {selectedRow.timeframe}) —{" "}
                {selectedRow.confluence}
              </h3>
            </div>
            <button
              type="button"
              onClick={() => setSelectedRow(null)}
              className="text-xs text-zinc-400 hover:text-white"
            >
              Close
            </button>
          </div>
          <p className="mt-2.5 text-xs text-zinc-200">{selectedRow.explanation}</p>
          <ul className="mt-2 list-disc space-y-1 pl-4 text-[11px] text-zinc-400">
            {selectedRow.confluence_reasons.map((r, i) => (
              <li key={i}>{r}</li>
            ))}
          </ul>
          <p className="mt-2 flex items-center gap-1.5 text-[10px] text-amber-300/90">
            <Activity className="h-3 w-3" />
            Educational market structure summary only; not a trading recommendation or win-probability score.
          </p>
        </div>
      )}
    </div>
  );
}
