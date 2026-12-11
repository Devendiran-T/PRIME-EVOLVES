import { Eye, EyeOff, Plus, RotateCcw, Search, Settings2, Star, Trash2, X } from "lucide-react";
import { useMemo, useState } from "react";
import { useChartAnalysisStore } from "../stores/useChartAnalysisStore";
import { useTerminalStore } from "../stores/useTerminalStore";
import type { IndicatorCategory } from "../types/terminal";
import type { IndicatorSettings } from "../utils/indicatorEngine";
import {
  INDICATOR_CATEGORIES,
  PLANNED_INDICATORS,
} from "../utils/indicators";

interface IndicatorPanelProps {
  volumeAvailable?: boolean;
  onAddPersist?: (id: string, settings: IndicatorSettings) => void;
  onRemovePersist?: (id: string) => void;
}

const VOLUME_INDICATOR_IDS = new Set(["vwap", "volume", "obv", "mfi", "ad_line"]);

const MULTI_INSTANCE_IDS = new Set(["sma", "ema", "wma"]);

function defaultSettingsFor(id: string, instanceIndex = 0): IndicatorSettings {
  const maColors = ["#c8ff29", "#38bdf8", "#f59e0b", "#a78bfa"];
  const basePeriod =
    id === "ema"
      ? instanceIndex === 0
        ? 20
        : instanceIndex === 1
        ? 50
        : 200
      : id === "bollinger" || id === "cci"
      ? 20
      : 14;
  return {
    ...(id === "stochastic"
      ? { kPeriod: 14, dPeriod: 3, smooth: 3, overbought: 80, oversold: 20 }
      : id === "rsi"
      ? { period: 14, overbought: 70, oversold: 30 }
      : id === "macd"
      ? { fastPeriod: 12, slowPeriod: 26, signalPeriod: 9 }
      : id === "psar"
      ? { step: 0.02, maxStep: 0.2 }
      : id === "ichimoku"
      ? {
          tenkanPeriod: 9,
          kijunPeriod: 26,
          senkouBPeriod: 52,
          displacement: 26,
          showTenkan: true,
          showKijun: true,
          showSenkouA: true,
          showSenkouB: true,
          showChikou: true,
          bullishColor: "#20C997",
          bearishColor: "#F05D5E",
        }
      : id === "vwap"
      ? { sessionReset: true }
      : {
          period: basePeriod,
          fastPeriod: id === "awesome" ? 5 : 12,
          slowPeriod: id === "awesome" ? 34 : 26,
          signalPeriod: 9,
          stdDev: id === "bollinger" ? 2 : undefined,
        }),
    source: "close",
    color: maColors[instanceIndex % maColors.length],
    lineWidth: 2,
    lineStyle: "solid",
  };
}

export function IndicatorPanel({
  volumeAvailable = true,
  onAddPersist,
  onRemovePersist,
}: IndicatorPanelProps) {
  const {
    indicatorPanelOpen,
    setIndicatorPanelOpen,
    addIndicator: addLegacyId,
    removeIndicator: removeLegacyId,
  } = useTerminalStore();

  const {
    activeIndicators,
    favoriteIndicators,
    recentIndicators,
    addOrEnableIndicator,
    toggleIndicatorVisibility,
    removeActiveIndicator,
    resetIndicators,
    toggleFavoriteIndicator,
    setEditingIndicatorId,
  } = useChartAnalysisStore();

  const [search, setSearch] = useState("");
  const [activeCategory, setActiveCategory] = useState<
    IndicatorCategory | "ALL" | "FAVORITES"
  >("ALL");

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return PLANNED_INDICATORS.filter((ind) => {
      if (activeCategory === "FAVORITES") {
        if (!favoriteIndicators.includes(ind.id)) return false;
      } else if (activeCategory !== "ALL" && ind.category !== activeCategory) {
        return false;
      }
      if (!q) return true;
      return (
        ind.name.toLowerCase().includes(q) ||
        ind.shortName.toLowerCase().includes(q) ||
        ind.category.toLowerCase().includes(q)
      );
    });
  }, [search, activeCategory, favoriteIndicators]);

  if (!indicatorPanelOpen) return null;

  const handleAdd = (id: string) => {
    const existingCount = activeIndicators.filter((i) => i.id === id).length;
    const defaults = defaultSettingsFor(id, existingCount);
    addOrEnableIndicator(id, defaults);
    addLegacyId(id);
    onAddPersist?.(id, defaults);
  };

  const handleRemove = (targetKey: string, indicatorType: string) => {
    removeActiveIndicator(targetKey);
    removeLegacyId(indicatorType);
    onRemovePersist?.(targetKey);
  };

  return (
    <div
      role="dialog"
      aria-label="Indicators panel"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4"
    >
      <div className="flex max-h-[85vh] w-full max-w-2xl flex-col rounded-xl border border-borderSubtle bg-surface shadow-2xl">
        <header className="flex items-center justify-between border-b border-borderSubtle px-5 py-3.5">
          <div>
            <h2 className="text-sm font-semibold text-white">
              Technical Indicators
            </h2>
            <p className="text-[11px] text-slate-400">
              Chart analysis tools only — indicators are not guaranteed trading
              signals.
            </p>
          </div>
          <button
            type="button"
            onClick={() => setIndicatorPanelOpen(false)}
            aria-label="Close indicators panel"
            className="rounded p-1 text-slate-400 hover:bg-elevated hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </header>

        <div className="space-y-3 border-b border-borderSubtle px-5 py-3">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search indicators (SMA, RSI, MACD, Bollinger...)"
              aria-label="Search indicators"
              className="w-full rounded-md border border-borderSubtle bg-canvas py-1.5 pl-8 pr-3 text-xs text-slate-100"
            />
          </div>

          <div className="flex flex-wrap gap-1.5">
            <button
              type="button"
              onClick={() => setActiveCategory("FAVORITES")}
              className={`inline-flex items-center gap-1 rounded px-2.5 py-1 text-[11px] font-medium ${
                activeCategory === "FAVORITES"
                  ? "bg-accent text-slate-950 font-bold"
                  : "bg-canvas text-slate-400 hover:text-white"
              }`}
            >
              <Star className="h-3 w-3" />
              <span>Favorites</span>
            </button>
            <button
              type="button"
              onClick={() => setActiveCategory("ALL")}
              className={`rounded px-2.5 py-1 text-[11px] font-medium ${
                activeCategory === "ALL"
                  ? "bg-accent text-slate-950 font-bold"
                  : "bg-canvas text-slate-400 hover:text-white"
              }`}
            >
              All
            </button>
            {INDICATOR_CATEGORIES.map((cat) => (
              <button
                key={cat}
                type="button"
                onClick={() => setActiveCategory(cat)}
                className={`rounded px-2.5 py-1 text-[11px] font-medium ${
                  activeCategory === cat
                    ? "bg-accent text-slate-950 font-bold"
                    : "bg-canvas text-slate-400 hover:text-white"
                }`}
              >
                {cat}
              </button>
            ))}
          </div>

          {recentIndicators.length > 0 && (
            <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
              <span className="text-slate-500">Recent:</span>
              {recentIndicators.map((rid) => (
                <button
                  key={rid}
                  type="button"
                  onClick={() => handleAdd(rid)}
                  className="rounded bg-elevated px-2 py-0.5 font-mono text-slate-300 hover:text-white"
                >
                  {rid.toUpperCase()}
                </button>
              ))}
            </div>
          )}

          {activeIndicators.length > 0 && (
            <div className="flex flex-wrap items-center justify-between gap-2 pt-1">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-[11px] font-medium text-slate-400">
                  Active:
                </span>
                {activeIndicators.map((item) => {
                  const def = PLANNED_INDICATORS.find((i) => i.id === item.id);
                  const key = item.instanceId ?? item.id;
                  const periodBadge = item.settings.period
                    ? `(${item.settings.period})`
                    : "";
                  return (
                    <span
                      key={key}
                      className={`inline-flex items-center gap-1 rounded px-2 py-0.5 text-[11px] font-medium ${
                        item.visibility
                          ? "bg-accent/15 text-accent"
                          : "bg-elevated text-slate-400"
                      }`}
                    >
                      {def?.shortName ?? item.id}
                      {periodBadge}
                      <button
                        type="button"
                        onClick={() => toggleIndicatorVisibility(key)}
                        aria-label={
                          item.visibility
                            ? `Hide ${def?.name ?? item.id}`
                            : `Show ${def?.name ?? item.id}`
                        }
                      >
                        {item.visibility ? (
                          <Eye className="h-3 w-3" />
                        ) : (
                          <EyeOff className="h-3 w-3" />
                        )}
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditingIndicatorId(key)}
                        aria-label={`Configure ${def?.name ?? item.id}`}
                      >
                        <Settings2 className="h-3 w-3" />
                      </button>
                      <button
                        type="button"
                        onClick={() => handleRemove(key, item.id)}
                        aria-label={`Remove ${def?.name ?? item.id}`}
                      >
                        <Trash2 className="h-3 w-3" />
                      </button>
                    </span>
                  );
                })}
              </div>

              <button
                type="button"
                onClick={resetIndicators}
                className="inline-flex items-center gap-1 text-[11px] text-slate-400 hover:text-white"
              >
                <RotateCcw className="h-3 w-3" />
                <span>Remove All</span>
              </button>
            </div>
          )}
        </div>

        <div className="flex-1 space-y-2 overflow-y-auto p-5">
          {filtered.map((ind) => {
            const added = activeIndicators.some((a) => a.id === ind.id);
            const isFav = favoriteIndicators.includes(ind.id);
            const volBlocked = !volumeAvailable && VOLUME_INDICATOR_IDS.has(ind.id);

            return (
              <div
                key={ind.id}
                className="flex items-center justify-between rounded-lg border border-borderSubtle bg-canvas px-3.5 py-2.5"
              >
                <div className="min-w-0 pr-3">
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => toggleFavoriteIndicator(ind.id)}
                      aria-label={`Favorite ${ind.name}`}
                      className="text-slate-500 hover:text-amber-400"
                    >
                      <Star
                        className={`h-3.5 w-3.5 ${
                          isFav ? "fill-amber-400 text-amber-400" : ""
                        }`}
                      />
                    </button>
                    <span className="font-mono text-xs font-semibold text-white">
                      {ind.shortName}
                    </span>
                    <span className="text-xs font-medium text-slate-200">
                      {ind.name}
                    </span>
                    <span className="rounded bg-elevated px-1.5 py-0.5 text-[10px] text-slate-400">
                      {ind.category}
                    </span>
                  </div>
                  <p className="mt-0.5 text-[11px] text-slate-500">
                    {volBlocked
                      ? "Disabled: current provider does not supply volume data."
                      : ind.description}
                  </p>
                </div>

                <button
                  type="button"
                  disabled={volBlocked}
                  onClick={() => {
                    if (added && !MULTI_INSTANCE_IDS.has(ind.id)) {
                      const match = activeIndicators.find((a) => a.id === ind.id);
                      handleRemove(match?.instanceId ?? ind.id, ind.id);
                    } else {
                      handleAdd(ind.id);
                    }
                  }}
                  className={`inline-flex shrink-0 items-center gap-1 rounded px-2.5 py-1 text-xs font-semibold disabled:cursor-not-allowed disabled:opacity-40 ${
                    added && !MULTI_INSTANCE_IDS.has(ind.id)
                      ? "border border-borderSubtle text-slate-300 hover:bg-elevated"
                      : "bg-accent text-slate-950 hover:bg-accentHover"
                  }`}
                >
                  <Plus className="h-3 w-3" />
                  <span>
                    {MULTI_INSTANCE_IDS.has(ind.id)
                      ? added
                        ? "Add Another"
                        : "Add"
                      : added
                      ? "Added"
                      : "Add"}
                  </span>
                </button>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
