import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bookmark, Trash2, X } from "lucide-react";
import { useState } from "react";
import type { MarketType } from "../../../types/market";
import { chartAnalysisService } from "../services/chartAnalysisService";
import { useChartAnalysisStore } from "../stores/useChartAnalysisStore";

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
    templatesModalOpen,
    setTemplatesModalOpen,
    activeIndicators,
    setActiveIndicators,
    resetIndicators,
  } = useChartAnalysisStore();

  const [name, setName] = useState("");
  const templatesQuery = useQuery({
    queryKey: ["chart-templates"],
    queryFn: () => chartAnalysisService.listTemplates(),
    enabled: templatesModalOpen,
    retry: false,
  });

  if (!templatesModalOpen) return null;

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

  const handleApply = async (templateId: number) => {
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

  const handleDelete = async (id: number) => {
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
            <h3 className="text-sm font-semibold text-white">Chart Templates</h3>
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
                  onClick={() => handleApply(tpl.id)}
                  className="rounded bg-accent/20 px-2.5 py-1 font-semibold text-accent hover:bg-accent/30"
                >
                  Apply
                </button>
                <button
                  type="button"
                  onClick={() => handleDelete(tpl.id)}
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

        <div className="flex justify-between border-t border-borderSubtle pt-3 text-xs">
          <button
            type="button"
            onClick={() => {
              resetIndicators();
              setTemplatesModalOpen(false);
            }}
            className="rounded border border-borderSubtle px-3 py-1.5 text-slate-300 hover:bg-elevated"
          >
            Reset Chart Indicators
          </button>
        </div>
      </div>
    </div>
  );
}
