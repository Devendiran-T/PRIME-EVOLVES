import { RotateCcw, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useChartAnalysisStore } from "../stores/useChartAnalysisStore";
import type { IndicatorSettings, PriceSource } from "../utils/indicatorEngine";
import { PLANNED_INDICATORS } from "../utils/indicators";

interface IndicatorSettingsModalProps {
  onPersistUpdate?: (
    indicatorKey: string,
    settings: IndicatorSettings,
    visibility: boolean
  ) => void;
}

export function IndicatorSettingsModal({
  onPersistUpdate,
}: IndicatorSettingsModalProps) {
  const {
    activeIndicators,
    editingIndicatorId,
    setEditingIndicatorId,
    updateIndicatorSettings,
  } = useChartAnalysisStore();

  const target = activeIndicators.find(
    (i) => (i.instanceId ?? i.id) === editingIndicatorId || i.id === editingIndicatorId
  );
  const def = PLANNED_INDICATORS.find((p) => p.id === target?.id);

  const [draft, setDraft] = useState<IndicatorSettings>(target?.settings ?? {});
  const [visible, setVisible] = useState<boolean>(target?.visibility ?? true);

  useEffect(() => {
    if (target) {
      setDraft({ ...target.settings });
      setVisible(target.visibility);
    }
  }, [editingIndicatorId, target]);

  if (!editingIndicatorId || !target || !def) return null;

  const targetKey = target.instanceId ?? target.id;
  const currentSettings: IndicatorSettings = {
    ...target.settings,
    ...draft,
  };

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();
    const clamped: IndicatorSettings = {
      ...currentSettings,
      ...(currentSettings.period !== undefined
        ? { period: Math.max(1, Math.min(250, Math.round(currentSettings.period))) }
        : {}),
      ...(currentSettings.lineWidth !== undefined
        ? { lineWidth: Math.max(1, Math.min(5, Math.round(currentSettings.lineWidth))) }
        : {}),
    };
    updateIndicatorSettings(targetKey, clamped, visible);
    onPersistUpdate?.(targetKey, clamped, visible);
    setEditingIndicatorId(null);
  };

  const handleRestoreDefaults = () => {
    const defaults: IndicatorSettings = {
      ...(def.id === "stochastic"
        ? { kPeriod: 14, dPeriod: 3, smooth: 3, overbought: 80, oversold: 20 }
        : def.id === "rsi"
        ? { period: 14, overbought: 70, oversold: 30 }
        : def.id === "macd"
        ? { fastPeriod: 12, slowPeriod: 26, signalPeriod: 9 }
        : def.id === "psar"
        ? { step: 0.02, maxStep: 0.2 }
        : def.id === "ichimoku"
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
        : def.id === "vwap"
        ? { sessionReset: true }
        : {
            period: def.id === "ema" || def.id === "bollinger" || def.id === "cci" ? 20 : 14,
            fastPeriod: def.id === "awesome" ? 5 : 12,
            slowPeriod: def.id === "awesome" ? 34 : 26,
            signalPeriod: 9,
            stdDev: 2,
          }),
      source: "close",
      color: "#c8ff29",
      lineWidth: 2,
      lineStyle: "solid",
    };
    setDraft(defaults);
    setVisible(true);
  };

  return (
    <div
      role="dialog"
      aria-label={`Settings for ${def.name}`}
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4"
    >
      <form
        onSubmit={handleSave}
        className="max-h-[85vh] w-full max-w-md space-y-4 overflow-y-auto rounded-xl border border-borderSubtle bg-surface p-5 shadow-2xl"
      >
        <header className="flex items-center justify-between border-b border-borderSubtle pb-3">
          <div>
            <h3 className="text-sm font-semibold text-white">
              {def.name} ({def.shortName})
            </h3>
            <p className="text-[11px] text-slate-400">{def.description}</p>
          </div>
          <button
            type="button"
            onClick={() => setEditingIndicatorId(null)}
            aria-label="Close indicator settings"
            className="rounded p-1 text-slate-400 hover:bg-elevated hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </header>

        <div className="grid grid-cols-2 gap-3 text-xs">
          {currentSettings.period !== undefined && (
            <div>
              <label className="block text-slate-400">Period</label>
              <input
                type="number"
                min={1}
                max={250}
                value={currentSettings.period}
                onChange={(e) =>
                  setDraft({ ...currentSettings, period: Number(e.target.value) })
                }
                className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
              />
            </div>
          )}

          {currentSettings.stdDev !== undefined && (
            <div>
              <label className="block text-slate-400">StdDev Multiplier</label>
              <input
                type="number"
                step="0.5"
                min={0.5}
                max={5}
                value={currentSettings.stdDev}
                onChange={(e) =>
                  setDraft({ ...currentSettings, stdDev: Number(e.target.value) })
                }
                className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
              />
            </div>
          )}

          {currentSettings.fastPeriod !== undefined && (
            <div>
              <label className="block text-slate-400">Fast Period</label>
              <input
                type="number"
                min={1}
                max={100}
                value={currentSettings.fastPeriod}
                onChange={(e) =>
                  setDraft({ ...currentSettings, fastPeriod: Number(e.target.value) })
                }
                className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
              />
            </div>
          )}

          {currentSettings.slowPeriod !== undefined && (
            <div>
              <label className="block text-slate-400">Slow Period</label>
              <input
                type="number"
                min={2}
                max={200}
                value={currentSettings.slowPeriod}
                onChange={(e) =>
                  setDraft({ ...currentSettings, slowPeriod: Number(e.target.value) })
                }
                className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
              />
            </div>
          )}

          {currentSettings.signalPeriod !== undefined && (
            <div>
              <label className="block text-slate-400">Signal Period</label>
              <input
                type="number"
                min={1}
                max={50}
                value={currentSettings.signalPeriod}
                onChange={(e) =>
                  setDraft({ ...currentSettings, signalPeriod: Number(e.target.value) })
                }
                className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
              />
            </div>
          )}

          {def.id === "stochastic" && (
            <>
              <div>
                <label className="block text-slate-400">%K Period</label>
                <input
                  type="number"
                  min={1}
                  max={100}
                  value={currentSettings.kPeriod ?? 14}
                  onChange={(e) =>
                    setDraft({ ...currentSettings, kPeriod: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400">%D Period</label>
                <input
                  type="number"
                  min={1}
                  max={50}
                  value={currentSettings.dPeriod ?? 3}
                  onChange={(e) =>
                    setDraft({ ...currentSettings, dPeriod: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400">Slowing</label>
                <input
                  type="number"
                  min={1}
                  max={50}
                  value={currentSettings.smooth ?? 3}
                  onChange={(e) =>
                    setDraft({ ...currentSettings, smooth: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
                />
              </div>
            </>
          )}

          {(def.id === "rsi" || def.id === "stochastic") && (
            <>
              <div>
                <label className="block text-slate-400">Overbought Level</label>
                <input
                  type="number"
                  min={50}
                  max={99}
                  value={currentSettings.overbought ?? (def.id === "rsi" ? 70 : 80)}
                  onChange={(e) =>
                    setDraft({ ...currentSettings, overbought: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400">Oversold Level</label>
                <input
                  type="number"
                  min={1}
                  max={50}
                  value={currentSettings.oversold ?? (def.id === "rsi" ? 30 : 20)}
                  onChange={(e) =>
                    setDraft({ ...currentSettings, oversold: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
                />
              </div>
            </>
          )}

          {def.id === "psar" && (
            <>
              <div>
                <label className="block text-slate-400">Acceleration Step</label>
                <input
                  type="number"
                  step="0.01"
                  min={0.01}
                  max={0.5}
                  value={currentSettings.step ?? 0.02}
                  onChange={(e) =>
                    setDraft({ ...currentSettings, step: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400">Max Acceleration</label>
                <input
                  type="number"
                  step="0.05"
                  min={0.05}
                  max={1}
                  value={currentSettings.maxStep ?? 0.2}
                  onChange={(e) =>
                    setDraft({ ...currentSettings, maxStep: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
                />
              </div>
            </>
          )}

          {def.id === "ichimoku" && (
            <>
              <div>
                <label className="block text-slate-400">Tenkan Period</label>
                <input
                  type="number"
                  min={2}
                  max={100}
                  value={currentSettings.tenkanPeriod ?? 9}
                  onChange={(e) =>
                    setDraft({ ...currentSettings, tenkanPeriod: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400">Kijun Period</label>
                <input
                  type="number"
                  min={5}
                  max={150}
                  value={currentSettings.kijunPeriod ?? 26}
                  onChange={(e) =>
                    setDraft({ ...currentSettings, kijunPeriod: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400">Senkou Span B</label>
                <input
                  type="number"
                  min={10}
                  max={250}
                  value={currentSettings.senkouBPeriod ?? 52}
                  onChange={(e) =>
                    setDraft({ ...currentSettings, senkouBPeriod: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
                />
              </div>
              <div>
                <label className="block text-slate-400">Displacement</label>
                <input
                  type="number"
                  min={1}
                  max={60}
                  value={currentSettings.displacement ?? 26}
                  onChange={(e) =>
                    setDraft({ ...currentSettings, displacement: Number(e.target.value) })
                  }
                  className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
                />
              </div>
            </>
          )}

          <div>
            <label className="block text-slate-400">Source Price</label>
            <select
              value={currentSettings.source ?? "close"}
              onChange={(e) =>
                setDraft({
                  ...currentSettings,
                  source: e.target.value as PriceSource,
                })
              }
              className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
            >
              <option value="close">Close</option>
              <option value="open">Open</option>
              <option value="high">High</option>
              <option value="low">Low</option>
              <option value="hl2">HL2</option>
            </select>
          </div>

          <div>
            <label className="block text-slate-400">Line Color</label>
            <input
              type="color"
              value={currentSettings.color ?? "#c8ff29"}
              onChange={(e) =>
                setDraft({ ...currentSettings, color: e.target.value })
              }
              className="mt-1 h-8 w-full rounded border border-borderSubtle bg-canvas p-0.5"
            />
          </div>

          <div>
            <label className="block text-slate-400">Line Width</label>
            <input
              type="number"
              min={1}
              max={5}
              value={currentSettings.lineWidth ?? 2}
              onChange={(e) =>
                setDraft({
                  ...currentSettings,
                  lineWidth: Number(e.target.value),
                })
              }
              className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
            />
          </div>

          <div>
            <label className="block text-slate-400">Line Style</label>
            <select
              value={currentSettings.lineStyle ?? "solid"}
              onChange={(e) =>
                setDraft({
                  ...currentSettings,
                  lineStyle: e.target.value as "solid" | "dashed" | "dotted",
                })
              }
              className="mt-1 w-full rounded border border-borderSubtle bg-canvas px-2.5 py-1.5 text-white"
            >
              <option value="solid">Solid</option>
              <option value="dashed">Dashed</option>
              <option value="dotted">Dotted</option>
            </select>
          </div>
        </div>

        {def.id === "vwap" && (
          <label className="flex items-center gap-2 text-xs text-slate-300">
            <input
              type="checkbox"
              checked={currentSettings.sessionReset ?? true}
              onChange={(e) =>
                setDraft({ ...currentSettings, sessionReset: e.target.checked })
              }
              className="rounded border-borderSubtle bg-canvas"
            />
            <span>Reset VWAP at daily UTC session open</span>
          </label>
        )}

        <label className="flex items-center gap-2 text-xs text-slate-300">
          <input
            type="checkbox"
            checked={visible}
            onChange={(e) => setVisible(e.target.checked)}
            className="rounded border-borderSubtle bg-canvas"
          />
          <span>Visible on chart</span>
        </label>

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-borderSubtle pt-3">
          <button
            type="button"
            onClick={handleRestoreDefaults}
            className="inline-flex items-center gap-1 rounded border border-borderSubtle px-3 py-1.5 text-xs text-slate-300 hover:bg-elevated"
          >
            <RotateCcw className="h-3 w-3" />
            <span>Restore Defaults</span>
          </button>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setEditingIndicatorId(null)}
              className="rounded border border-borderSubtle px-3 py-1.5 text-xs text-slate-300 hover:bg-elevated"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="rounded bg-accent px-4 py-1.5 text-xs font-bold text-slate-950 hover:bg-accentHover"
            >
              Apply Settings
            </button>
          </div>
        </div>
      </form>
    </div>
  );
}
