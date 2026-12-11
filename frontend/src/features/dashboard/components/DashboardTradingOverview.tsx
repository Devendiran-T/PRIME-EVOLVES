import { History } from "lucide-react";
import { Link } from "react-router-dom";
import { AnimatedNumber } from "../../../components/animations/AnimatedNumber";
import { Card } from "../../../components/common/Card";
import { EmptyState } from "../../../components/common/EmptyState";
import { StatusBadge } from "../../../components/common/StatusBadge";
import { ROUTES } from "../../../constants/routes";
import type {
  DashboardAnalytics,
  DashboardTradeItem,
} from "../../../services/dashboardService";

interface DashboardTradingOverviewProps {
  analytics: DashboardAnalytics | null;
  recentTrades: DashboardTradeItem[];
}

function getTradeBadge(trade: DashboardTradeItem) {
  if (trade.result === "WIN") return { label: "Won", variant: "success" as const };
  if (trade.result === "LOSS") return { label: "Lost", variant: "danger" as const };
  if (trade.result === "DRAW") return { label: "Draw", variant: "neutral" as const };
  if (trade.status === "OPEN") return { label: "Open", variant: "gold" as const };
  return { label: "Pending", variant: "warning" as const };
}

export function DashboardTradingOverview({
  analytics,
  recentTrades,
}: DashboardTradingOverviewProps) {
  const hasTrades = (analytics?.total_trades ?? 0) > 0 || recentTrades.length > 0;

  return (
    <Card
      title="Trading Activity Overview"
      subtitle="Recent Demo execution history and realized performance"
      actions={
        <Link
          to={ROUTES.HISTORY}
          className="text-xs font-semibold text-champagne hover:text-gold"
        >
          Full History →
        </Link>
      }
    >
      {hasTrades && analytics && analytics.total_trades > 0 && (
        <div className="mb-4 grid grid-cols-2 gap-2.5 sm:grid-cols-5">
          <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-2.5">
            <p className="text-[10px] text-textSecondary">Total Trades</p>
            <p className="mt-1 font-mono text-sm font-bold text-white">
              {analytics.total_trades}
            </p>
          </div>
          <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-2.5">
            <p className="text-[10px] text-textSecondary">Winning</p>
            <p className="mt-1 font-mono text-sm font-bold text-[#20C997]">
              {analytics.winning_trades}
            </p>
          </div>
          <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-2.5">
            <p className="text-[10px] text-textSecondary">Losing</p>
            <p className="mt-1 font-mono text-sm font-bold text-[#F05D5E]">
              {analytics.losing_trades}
            </p>
          </div>
          <div className="pe-gold-edge-card rounded-xl p-2.5">
            <p className="text-[10px] text-textSecondary">Win Rate</p>
            <p className="mt-1 font-mono text-sm font-bold text-champagne">
              <AnimatedNumber
                value={Number(analytics.win_rate)}
                formatter={(v) => `${v.toFixed(2)}%`}
              />
            </p>
          </div>
          <div className="pe-gold-edge-card col-span-2 rounded-xl p-2.5 sm:col-span-1">
            <p className="text-[10px] text-textSecondary">Demo Net P&L</p>
            <p
              className={`mt-1 font-mono text-sm font-bold ${
                Number(analytics.net_pnl) >= 0
                  ? "text-[#20C997]"
                  : "text-[#F05D5E]"
              }`}
            >
              <AnimatedNumber
                value={Number(analytics.net_pnl)}
                formatter={(v) => `${v >= 0 ? "+" : ""}${v.toFixed(2)}`}
              />{" "}
              {analytics.currency}
            </p>
          </div>
        </div>
      )}

      {recentTrades.length === 0 ? (
        <EmptyState
          icon={<History className="h-5 w-5" />}
          title="No trading activity yet"
          description="Place a Demo trade in the Trading Terminal to track entry price, expiry, and P&L here."
          action={
            <Link
              to={ROUTES.TRADE}
              className="pe-gold-button inline-flex rounded-lg px-4 py-2 text-xs font-semibold"
            >
              Start Trading
            </Link>
          }
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-borderSubtle text-textSecondary">
                <th className="py-2 pr-3 font-medium">Asset</th>
                <th className="py-2 pr-3 font-medium">Direction</th>
                <th className="py-2 pr-3 font-medium">Amount</th>
                <th className="py-2 pr-3 font-medium">Entry / Exit</th>
                <th className="py-2 pr-3 font-medium">Result</th>
                <th className="py-2 text-right font-medium">P&L</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-borderSubtle/60">
              {recentTrades.map((t) => {
                const badge = getTradeBadge(t);
                const pnlNum =
                  t.profit_loss !== null ? Number(t.profit_loss) : null;
                return (
                  <tr key={t.id} className="hover:bg-obsidianPanel/70">
                    <td className="py-2.5 pr-3">
                      <p className="font-mono font-bold text-white">
                        {t.asset_symbol}
                      </p>
                      <p className="text-[10px] text-textSecondary">
                        {new Date(t.created_at).toLocaleString()}
                      </p>
                    </td>
                    <td className="py-2.5 pr-3">
                      <span
                        className={`font-mono font-bold ${
                          t.direction === "CALL"
                            ? "text-[#20C997]"
                            : "text-[#F05D5E]"
                        }`}
                      >
                        {t.direction}
                      </span>
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-white">
                      {Number(t.amount).toFixed(2)} {t.currency}
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-[11px] text-textSecondary">
                      {Number(t.entry_price).toFixed(5)} →{" "}
                      {t.settlement_price
                        ? Number(t.settlement_price).toFixed(5)
                        : "Open"}
                    </td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge label={badge.label} variant={badge.variant} />
                    </td>
                    <td className="py-2.5 text-right font-mono font-semibold">
                      {pnlNum !== null ? (
                        <span
                          className={
                            pnlNum >= 0 ? "text-[#20C997]" : "text-[#F05D5E]"
                          }
                        >
                          {pnlNum >= 0 ? "+" : ""}
                          {pnlNum.toFixed(2)} {t.currency}
                        </span>
                      ) : (
                        <span className="text-textSecondary">—</span>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
