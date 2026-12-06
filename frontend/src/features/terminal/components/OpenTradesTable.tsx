import { useEffect, useState } from "react";
import { StatusBadge } from "../../../components/common/StatusBadge";
import type { TradeRecord } from "../../../services/tradeService";

interface OpenTradesTableProps {
  trades: TradeRecord[];
}

function CountdownCell({ expiryTimestamp }: { expiryTimestamp: string }) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, []);

  const remaining = Math.max(
    0,
    Math.ceil((new Date(expiryTimestamp).getTime() - now) / 1000)
  );
  const mins = Math.floor(remaining / 60);
  const secs = remaining % 60;
  return (
    <span className="font-mono text-amber-300">
      {mins}:{String(secs).padStart(2, "0")}
    </span>
  );
}

export function OpenTradesTable({ trades }: OpenTradesTableProps) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-xs">
        <thead>
          <tr className="border-b border-borderSubtle text-[11px] text-slate-500">
            <th className="py-2 pr-4 font-medium">Trade ID</th>
            <th className="py-2 pr-4 font-medium">Asset</th>
            <th className="py-2 pr-4 font-medium">Market</th>
            <th className="py-2 pr-4 font-medium">Direction</th>
            <th className="py-2 pr-4 font-medium">Entry Price</th>
            <th className="py-2 pr-4 font-medium">Amount</th>
            <th className="py-2 pr-4 font-medium">Expiry</th>
            <th className="py-2 pr-4 font-medium">Remaining</th>
            <th className="py-2 font-medium">Status</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-borderSubtle/50">
          {trades.length === 0 ? (
            <tr>
              <td colSpan={9} className="py-6 text-center text-xs text-slate-500">
                No open trades for this account.
              </td>
            </tr>
          ) : (
            trades.map((t) => (
              <tr key={t.id}>
                <td className="py-2 pr-4 font-mono text-slate-300">
                  {t.public_trade_id}
                </td>
                <td className="py-2 pr-4 font-mono font-semibold text-white">
                  {t.asset_symbol ?? `#${t.asset_id}`}
                </td>
                <td className="py-2 pr-4">
                  <StatusBadge
                    label={t.market_type}
                    variant={t.market_type === "LIVE" ? "success" : "warning"}
                  />
                </td>
                <td className="py-2 pr-4">
                  <StatusBadge
                    label={t.direction}
                    variant={t.direction === "CALL" ? "success" : "danger"}
                  />
                </td>
                <td className="py-2 pr-4 font-mono text-slate-200">
                  {Number(t.entry_price).toFixed(5)}
                </td>
                <td className="py-2 pr-4 font-mono text-slate-200">
                  {Number(t.amount).toFixed(2)} {t.currency}
                </td>
                <td className="py-2 pr-4 text-slate-400">
                  {new Date(t.expiry_timestamp).toLocaleTimeString()}
                </td>
                <td className="py-2 pr-4">
                  <CountdownCell expiryTimestamp={t.expiry_timestamp} />
                </td>
                <td className="py-2">
                  <StatusBadge label={t.status} variant="warning" />
                </td>
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
