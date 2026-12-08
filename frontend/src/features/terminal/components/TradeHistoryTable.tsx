import { StatusBadge } from "../../../components/common/StatusBadge";
import type { TradeRecord } from "../../../services/tradeService";

interface TradeHistoryTableProps {
  trades: TradeRecord[];
  onSelectTrade?: (trade: TradeRecord) => void;
}

export function TradeHistoryTable({ trades, onSelectTrade }: TradeHistoryTableProps) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-xs">
        <thead>
          <tr className="border-b border-borderSubtle text-[11px] text-slate-500">
            <th className="py-2 pr-3 font-medium">Trade ID</th>
            <th className="py-2 pr-3 font-medium">Date</th>
            <th className="py-2 pr-3 font-medium">Asset</th>
            <th className="py-2 pr-3 font-medium">Market</th>
            <th className="py-2 pr-3 font-medium">Direction</th>
            <th className="py-2 pr-3 font-medium">Entry</th>
            <th className="py-2 pr-3 font-medium">Settlement</th>
            <th className="py-2 pr-3 font-medium">Stake / Payout</th>
            <th className="py-2 pr-3 font-medium">P&amp;L</th>
            <th className="py-2 font-medium">Result</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-borderSubtle/50">
          {trades.length === 0 ? (
            <tr>
              <td colSpan={10} className="py-6 text-center text-xs text-slate-500">
                No settled trade history available for this account.
              </td>
            </tr>
          ) : (
            trades.map((t) => {
              const pnl = t.profit_loss !== null ? Number(t.profit_loss) : null;
              const resultLabel =
                t.result === "DRAW" ? "REFUNDED" : t.result ?? t.status;
              return (
                <tr
                  key={t.id}
                  onClick={() => onSelectTrade?.(t)}
                  className={
                    onSelectTrade
                      ? "cursor-pointer transition-colors hover:bg-white/[0.04]"
                      : undefined
                  }
                >
                  <td className="py-2 pr-3 font-mono text-slate-300">
                    <span className="mr-1.5 rounded bg-gold/15 px-1 py-0.5 text-[9px] font-bold text-champagne">
                      DEMO
                    </span>
                    {t.public_trade_id}
                  </td>
                  <td className="py-2 pr-3 text-slate-400">
                    {new Date(t.created_at).toLocaleString()}
                  </td>
                  <td className="py-2 pr-3 font-mono font-semibold text-white">
                    {t.asset_symbol ?? `#${t.asset_id}`}
                    {t.asset_category ? (
                      <span className="ml-1.5 text-[10px] text-zinc-500">
                        {t.asset_category}
                      </span>
                    ) : null}
                  </td>
                  <td className="py-2 pr-3">
                    <StatusBadge
                      label={t.market_type}
                      variant={t.market_type === "LIVE" ? "success" : "warning"}
                    />
                  </td>
                  <td className="py-2 pr-3">
                    <StatusBadge
                      label={t.direction}
                      variant={t.direction === "CALL" ? "success" : "danger"}
                    />
                  </td>
                  <td className="py-2 pr-3 font-mono text-slate-200">
                    {Number(t.entry_price).toFixed(5)}
                  </td>
                  <td className="py-2 pr-3 font-mono text-slate-200">
                    {t.settlement_price ? Number(t.settlement_price).toFixed(5) : "—"}
                  </td>
                  <td className="py-2 pr-3 font-mono text-slate-200">
                    {Number(t.amount).toFixed(2)} {t.currency} ·{" "}
                    <span className="text-champagne">
                      {Number(t.payout_percentage).toFixed(0)}%
                    </span>
                  </td>
                  <td
                    className={`py-2 pr-3 font-mono font-semibold ${
                      pnl !== null && pnl > 0
                        ? "text-emerald-400"
                        : pnl !== null && pnl < 0
                        ? "text-rose-400"
                        : "text-slate-300"
                    }`}
                  >
                    {pnl !== null ? `${pnl > 0 ? "+" : ""}${pnl.toFixed(2)}` : "—"}
                  </td>
                  <td className="py-2">
                    <StatusBadge
                      label={resultLabel}
                      variant={
                        t.result === "WIN"
                          ? "success"
                          : t.result === "LOSS"
                          ? "danger"
                          : "neutral"
                      }
                    />
                  </td>
                </tr>
              );
            })
          )}
        </tbody>
      </table>
    </div>
  );
}
