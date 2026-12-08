import { BarChart3 } from "lucide-react";
import { Card } from "../../../components/common/Card";
import { EmptyState } from "../../../components/common/EmptyState";
import type {
  AnalyticsPeriod,
  DashboardAnalytics,
} from "../../../services/dashboardService";

interface DashboardAnalyticsPanelProps {
  period: AnalyticsPeriod;
  analytics: DashboardAnalytics | null;
  onPeriodChange: (period: AnalyticsPeriod) => void;
}

const PERIOD_OPTIONS: Array<{ id: AnalyticsPeriod; label: string }> = [
  { id: "today", label: "Today" },
  { id: "7d", label: "7 Days" },
  { id: "30d", label: "30 Days" },
  { id: "all", label: "All Time" },
];

export function DashboardAnalyticsPanel({
  period,
  analytics,
  onPeriodChange,
}: DashboardAnalyticsPanelProps) {
  const points = analytics?.trend_points ?? [];
  const maxAbs = Math.max(
    1,
    ...points.map((p) => Math.abs(Number(p.trade_pnl)))
  );

  return (
    <Card
      title="Trading Performance Analytics"
      subtitle="Computed from settled historical Demo trades"
      actions={
        <div className="flex rounded-lg border border-borderSubtle bg-obsidian p-0.5 text-[11px]">
          {PERIOD_OPTIONS.map((opt) => (
            <button
              key={opt.id}
              type="button"
              onClick={() => onPeriodChange(opt.id)}
              className={`rounded-md px-2.5 py-1 font-semibold transition ${
                period === opt.id
                  ? "bg-gold/20 text-champagne"
                  : "text-textSecondary hover:text-white"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      }
    >
      {!analytics || points.length === 0 ? (
        <EmptyState
          icon={<BarChart3 className="h-5 w-5" />}
          title="Insufficient trading history"
          description="Settled Demo trades for this time period will generate real win rate and P&L trend metrics here."
        />
      ) : (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
            <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3">
              <p className="text-[11px] text-textSecondary">Settled Trades</p>
              <p className="mt-1 font-mono text-lg font-bold text-white">
                {analytics.total_trades}
              </p>
            </div>
            <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3">
              <p className="text-[11px] text-textSecondary">Win / Loss</p>
              <p className="mt-1 font-mono text-lg font-bold text-white">
                <span className="text-[#20C997]">{analytics.winning_trades}</span>
                {" / "}
                <span className="text-[#F05D5E]">{analytics.losing_trades}</span>
              </p>
            </div>
            <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3">
              <p className="text-[11px] text-textSecondary">Win Percentage</p>
              <p className="mt-1 font-mono text-lg font-bold text-champagne">
                {Number(analytics.win_rate).toFixed(2)}%
              </p>
            </div>
            <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3">
              <p className="text-[11px] text-textSecondary">Net P&L</p>
              <p
                className={`mt-1 font-mono text-lg font-bold ${
                  Number(analytics.net_pnl) >= 0
                    ? "text-[#20C997]"
                    : "text-[#F05D5E]"
                }`}
              >
                {Number(analytics.net_pnl) >= 0 ? "+" : ""}
                {Number(analytics.net_pnl).toFixed(2)} {analytics.currency}
              </p>
            </div>
          </div>

          <div
            aria-label="Realized trade P&L trend"
            className="flex h-36 items-end gap-1.5 rounded-xl border border-borderSubtle bg-obsidianPanel p-4"
          >
            {points.map((pt) => {
              const pnl = Number(pt.trade_pnl);
              const pct = Math.max(12, Math.round((Math.abs(pnl) / maxAbs) * 100));
              return (
                <div
                  key={`${pt.label}-${pt.timestamp}`}
                  className="flex flex-1 flex-col items-center justify-end gap-1"
                  title={`${pt.label}: ${pnl >= 0 ? "+" : ""}${pnl.toFixed(2)}`}
                >
                  <div
                    className={`w-full max-w-[26px] rounded-t-md transition-all ${
                      pnl >= 0 ? "bg-[#20C997]" : "bg-[#F05D5E]"
                    }`}
                    style={{ height: `${pct}%` }}
                  />
                  <span className="font-mono text-[9px] text-textSecondary">
                    {pt.label}
                  </span>
                </div>
              );
            })}
          </div>
        </div>
      )}
    </Card>
  );
}
