import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, Copy, Edit3, RotateCcw, Trash2, X } from "lucide-react";
import { useState } from "react";
import type { MarketType } from "../../../types/market";
import {
  chartAnalysisService,
  type SavedChartLayout,
} from "../services/chartAnalysisService";
import { useChartAnalysisStore } from "../stores/useChartAnalysisStore";
import { useTerminalStore } from "../stores/useTerminalStore";
import type { ChartAppearancePreferences, ChartType } from "../types/terminal";

interface ChartTemplatesModalProps {
  assetId: number | null;
  marketType: MarketType | undefined;
  timeframe: string;
}

export function ChartTemplatesModal({
  assetId,
  marketType,
  timeframe,
}: ChartTemplatesModalProps) {
  const queryClient = useQueryClient();
  const {
    chartType,
    chartPreferences,
    hydrateChartPreferences,
    setTimeframe,
  } = useTerminalStore();
  const {
    templatesModalOpen,
    setTemplatesModalOpen,
    activeIndicators,
    drawings,
    setActiveIndicators,
    setDrawings,
    resetIndicators,
    clearDrawingsLocal,
  } = useChartAnalysisStore();

  const [tab, setTab] = useState<"layouts" | "templates">("layouts");
  const [name, setName] = useState("");
  const [editingLayoutId, setEditingLayoutId] = useState<number | null>(null);
  const [renameText, setRenameText] = useState("");

  const templatesQuery = useQuery({
    queryKey: ["chart-templates"],
    queryFn: () => chartAnalysisService.listTemplates(),
    enabled: templatesModalOpen,
    retry: false,
  });

  const layoutsQuery = useQuery({
    queryKey: ["chart-layouts", assetId ?? "all", marketType ?? "all"],
    queryFn: () => chartAnalysisService.listLayouts(assetId ?? undefined, marketType),
    enabled: templatesModalOpen,
    retry: false,
  });

  if (!templatesModalOpen) return null;

  const handleSaveLayout = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim() || !assetId || !marketType) return;
    await chartAnalysisService.createLayout({
      layout_name: name.trim(),
      asset_id: assetId,
      market_type: marketType,
      timeframe,
      layout_config_json: {
        indicators: activeIndicators.map((i) => ({
          indicator_name: i.id,
          configuration_json: i.settings,
          visibility: i.visibility,
        })),
        drawings: drawings.map((d) => ({
          drawing_type: d.drawingType,
          drawing_data_json: d.data,
        })),
        chart_type: chartType,
        display_settings: { ...chartPreferences },
      },
    });
    setName("");
    queryClient.invalidateQueries({ queryKey: ["chart-layouts"] });
  };

  const handleLoadLayout = (layout: SavedChartLayout) => {
    if (marketType && layout.market_type !== marketType) return;
    const cfg = layout.layout_config_json;
    if (cfg.indicators) {
      setActiveIndicators(
        cfg.indicators.map((i, idx) => ({
          instanceId: `${i.indicator_name}-layout-${layout.id}-${idx}`,
          id: i.indicator_name,
          settings: i.configuration_json,
          visibility: i.visibility,
        }))
      );
    }
    if (cfg.drawings) {
      setDrawings(
        cfg.drawings.map((d, idx) => ({
          localId: `layout-${layout.id}-${idx}-${Date.now()}`,
          drawingType: d.drawing_type,
          data: d.drawing_data_json,
        }))
      );
    }
    if (layout.timeframe) {
      setTimeframe(layout.timeframe);
    }
    hydrateChartPreferences({
      ...(cfg.chart_type ? { chartType: cfg.chart_type as ChartType } : {}),
      ...((cfg.display_settings as Partial<ChartAppearancePreferences>) ?? {}),
    });
    setTemplatesModalOpen(false);
  };

  const handleRenameLayout = async (id: number) => {
    if (!renameText.trim()) return;
    await chartAnalysisService.updateLayout(id, { layout_name: renameText.trim() });
    setEditingLayoutId(null);
    setRenameText("");
    queryClient.invalidateQueries({ queryKey: ["chart-layouts"] });
  };

  const handleDuplicateLayout = async (id: number) => {
    await chartAnalysisService.duplicateLayout(id);
    queryClient.invalidateQueries({ queryKey: ["chart-layouts"] });
  };

  const handleDeleteLayout = async (id: number) => {
    await chartAnalysisService.deleteLayout(id);
    queryClient.invalidateQueries({ queryKey: ["chart-layouts"] });
  };

  const handleResetWorkspace = () => {
    resetIndicators();
    clearDrawingsLocal();
  };

  const handleSaveTemplate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name.trim()) return;
    await chartAnalysisService.createTemplate({
      template_name: name.trim(),
      configuration_json: {
        indicators: activeIndicators.map((i) => ({
          indicator_name: i.id,
          configuration_json: i.settings,
          visibility: i.visibility,
        })),
      },
    });
    setName("");
    queryClient.invalidateQueries({ queryKey: ["chart-templates"] });
  };

  const handleApplyTemplate = async (templateId: number) => {
    if (!assetId || !marketType) return;
    const applied = await chartAnalysisService.applyTemplate(templateId, {
      asset_id: assetId,
      market_type: marketType,
      timeframe,
    });
    setActiveIndicators(
      applied.map((item) => ({
        id: item.indicator_name,
        backendId: item.id,
        settings: item.configuration_json,
        visibility: item.visibility,
      }))
    );
    setTemplatesModalOpen(false);
  };

  const handleDeleteTemplate = async (id: number) => {
    await chartAnalysisService.deleteTemplate(id);
    queryClient.invalidateQueries({ queryKey: ["chart-templates"] });
  };

  return (
    <div
      role="dialog"
      aria-label="Chart templates"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4"
    >
      <div className="w-full max-w-lg space-y-4 rounded-xl border border-borderSubtle bg-surface p-5 shadow-2xl">
        <header className="flex items-center justify-between border-b border-borderSubtle pb-3">
          <div className="flex items-center gap-2">
            <Bookmark className="h-4 w-4 text-accent" />
            <h3 className="text-sm font-semibold text-white">
              Chart Layouts & Templates
            </h3>
          </div>
          <button
            type="button"
            onClick={() => setTemplatesModalOpen(false)}
            aria-label="Close templates"
            className="rounded p-1 text-slate-400 hover:bg-elevated hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </header>

        <div className="flex items-center justify-between border-b border-borderSubtle pb-2">
          <div className="flex gap-1.5">
            <button
              type="button"
              onClick={() => setTab("layouts")}
              className={`rounded-md px-3 py-1 text-xs font-semibold ${
                tab === "layouts"
                  ? "bg-accent text-slate-950"
                  : "bg-canvas text-slate-400 hover:text-white"
              }`}
            >
              Saved Layouts
            </button>
            <button
              type="button"
              onClick={() => setTab("templates")}
              className={`rounded-md px-3 py-1 text-xs font-semibold ${
                tab === "templates"
                  ? "bg-accent text-slate-950"
                  : "bg-canvas text-slate-400 hover:text-white"
              }`}
            >
              Indicator Templates
            </button>
          </div>

          <button
            type="button"
            onClick={handleResetWorkspace}
            className="inline-flex items-center gap-1 rounded border border-borderSubtle px-2.5 py-1 text-[11px] text-slate-300 hover:bg-elevated"
          >
            <RotateCcw className="h-3 w-3" />
            <span>Reset Layout</span>
          </button>
        </div>

        {tab === "layouts" ? (
          <>
            <form onSubmit={handleSaveLayout} className="flex gap-2">
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder={`Save ${marketType ?? "LIVE"} layout (indicators + drawings)...`}
                className="flex-1 rounded border border-borderSubtle bg-canvas px-3 py-1.5 text-xs text-white"
              />
              <button
                type="submit"
                disabled={!assetId || !marketType}
                className="rounded bg-accent px-3 py-1.5 text-xs font-bold text-slate-950 hover:bg-accentHover disabled:opacity-40"
              >
                Save Layout
              </button>
            </form>

            <div className="max-h-60 space-y-2 overflow-y-auto">
              {(layoutsQuery.data ?? []).map((layout) => (
                <div
                  key={layout.id}
                  className="flex items-center justify-between gap-2 rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-xs"
                >
                  <div className="min-w-0 flex-1">
                    {editingLayoutId === layout.id ? (
                      <div className="flex items-center gap-1.5">
                        <input
                          type="text"
                          value={renameText}
                          onChange={(e) => setRenameText(e.target.value)}
                          className="w-full rounded border border-borderSubtle bg-surface px-2 py-0.5 text-xs text-white"
                        />
                        <button
                          type="button"
                          onClick={() => handleRenameLayout(layout.id)}
                          className="rounded bg-accent px-2 py-0.5 text-[11px] font-bold text-slate-950"
                        >
                          OK
                        </button>
                      </div>
                    ) : (
                      <>
                        <p className="truncate font-semibold text-white">
                          {layout.layout_name}
                        </p>
                        <p className="text-[11px] text-slate-400">
                          {layout.market_type} · {layout.timeframe} ·{" "}
                          {layout.layout_config_json.indicators?.length ?? 0} ind ·{" "}
                          {layout.layout_config_json.drawings?.length ?? 0} drw
                        </p>
                      </>
                    )}
                  </div>
                  <div className="flex items-center gap-1">
                    <button
                      type="button"
                      onClick={() => handleLoadLayout(layout)}
                      className="rounded bg-accent/20 px-2.5 py-1 font-semibold text-accent hover:bg-accent/30"
                    >
                      Load
                    </button>
                    <button
                      type="button"
                      aria-label={`Rename ${layout.layout_name}`}
                      onClick={() => {
                        setEditingLayoutId(layout.id);
                        setRenameText(layout.layout_name);
                      }}
                      className="rounded p-1 text-slate-400 hover:text-white"
                    >
                      <Edit3 className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      aria-label={`Duplicate ${layout.layout_name}`}
                      onClick={() => handleDuplicateLayout(layout.id)}
                      className="rounded p-1 text-slate-400 hover:text-white"
                    >
                      <Copy className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteLayout(layout.id)}
                      aria-label={`Delete ${layout.layout_name}`}
                      className="rounded p-1 text-slate-400 hover:text-rose-400"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
              {(layoutsQuery.data ?? []).length === 0 && (
                <p className="py-4 text-center text-xs text-slate-500">
                  No saved layouts for this {marketType ?? "LIVE"} market yet.
                </p>
              )}
            </div>
          </>
        ) : (
          <>
            <form onSubmit={handleSaveTemplate} className="flex gap-2">
              <input
                type="text"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Save current indicators as template..."
                className="flex-1 rounded border border-borderSubtle bg-canvas px-3 py-1.5 text-xs text-white"
              />
              <button
                type="submit"
                className="rounded bg-accent px-3 py-1.5 text-xs font-bold text-slate-950 hover:bg-accentHover"
              >
                Save
              </button>
            </form>

            <div className="max-h-60 space-y-2 overflow-y-auto">
              {(templatesQuery.data ?? []).map((tpl) => (
                <div
                  key={tpl.id}
                  className="flex items-center justify-between rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-xs"
                >
                  <div>
                    <p className="font-semibold text-white">{tpl.template_name}</p>
                    <p className="text-[11px] text-slate-400">
                      {tpl.configuration_json.indicators?.length ?? 0} indicator(s)
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => handleApplyTemplate(tpl.id)}
                      className="rounded bg-accent/20 px-2.5 py-1 font-semibold text-accent hover:bg-accent/30"
                    >
                      Apply
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDeleteTemplate(tpl.id)}
                      aria-label={`Delete ${tpl.template_name}`}
                      className="rounded p-1 text-slate-400 hover:text-rose-400"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              ))}
              {(templatesQuery.data ?? []).length === 0 && (
                <p className="py-4 text-center text-xs text-slate-500">
                  No saved chart templates yet.
                </p>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}
