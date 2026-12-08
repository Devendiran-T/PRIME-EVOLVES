import type { TradingPerformance } from "../../services/historyService";

interface TradingPerformanceDashboardProps {
  performance: TradingPerformance | null;
}

export function TradingPerformanceDashboard({
  performance,
}: TradingPerformanceDashboardProps) {
  if (!performance) {
    return (
      <p className="text-xs text-textSecondary">
        Loading settled trading performance analytics...
      </p>
    );
  }

  return (
    <div className="space-y-5 text-xs">
      <div className="grid gap-3 sm:grid-cols-4">
        <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5">
          <p className="text-[10px] text-textSecondary">Settled Win Rate</p>
          <p className="mt-1 font-mono text-base font-bold text-gold">
            {Number(performance.win_rate).toFixed(1)}%
          </p>
        </div>
        <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5">
          <p className="text-[10px] text-textSecondary">Total Invested</p>
          <p className="mt-1 font-mono text-base font-bold text-white">
            ${Number(performance.total_invested).toFixed(2)}
          </p>
        </div>
        <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5">
          <p className="text-[10px] text-textSecondary">Gross Payouts</p>
          <p className="mt-1 font-mono text-base font-bold text-emerald-400">
            ${Number(performance.total_gross_payout).toFixed(2)}
          </p>
        </div>
        <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5">
          <p className="text-[10px] text-textSecondary">Average Stake</p>
          <p className="mt-1 font-mono text-base font-bold text-champagne">
            ${Number(performance.average_trade_amount).toFixed(2)}
          </p>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-4">
          <p className="mb-2 font-semibold text-white">LIVE vs OTC Performance</p>
          {performance.live_vs_otc.length === 0 ? (
            <p className="text-textSecondary">No settled trades recorded yet.</p>
          ) : (
            <div className="space-y-2">
              {performance.live_vs_otc.map((g) => (
                <div
                  key={g.group}
                  className="flex items-center justify-between border-b border-borderSubtle/50 pb-1.5"
                >
                  <span className="font-semibold text-white">{g.group}</span>
                  <span className="text-textSecondary">
                    {g.total_trades} trades ({g.win_rate}% win)
                  </span>
                  <span
                    className={`font-mono font-semibold ${
                      Number(g.net_pnl) >= 0 ? "text-emerald-400" : "text-rose-400"
                    }`}
                  >
                    ${Number(g.net_pnl).toFixed(2)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-4">
          <p className="mb-2 font-semibold text-white">Asset Class Performance</p>
          {performance.by_asset_class.length === 0 ? (
            <p className="text-textSecondary">No settled trades recorded yet.</p>
          ) : (
            <div className="space-y-2">
              {performance.by_asset_class.map((g) => (
                <div
                  key={g.group}
                  className="flex items-center justify-between border-b border-borderSubtle/50 pb-1.5"
                >
                  <span className="font-semibold text-white">{g.group}</span>
                  <span className="text-textSecondary">
                    {g.total_trades} trades ({g.win_rate}% win)
                  </span>
                  <span
                    className={`font-mono font-semibold ${
                      Number(g.net_pnl) >= 0 ? "text-emerald-400" : "text-rose-400"
                    }`}
                  >
                    ${Number(g.net_pnl).toFixed(2)}
                  </span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
