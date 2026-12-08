import { useEffect, useState } from "react";
import { StatusBadge } from "../../../components/common/StatusBadge";
import type { TradeRecord } from "../../../services/tradeService";

interface OpenTradesTableProps {
  trades: TradeRecord[];
  livePricesByAssetKey?: Record<string, string | null>;
  onSelectTrade?: (trade: TradeRecord) => void;
}

function CountdownCell({
  expiryTimestamp,
  serverTime,
}: {
  expiryTimestamp: string;
  serverTime?: string | null;
}) {
  const [clockOffsetMs] = useState(() =>
    serverTime ? new Date(serverTime).getTime() - Date.now() : 0
  );
  const [now, setNow] = useState(() => Date.now());

  useEffect(() => {
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, []);

  const authoritativeNow = now + clockOffsetMs;
  const remaining = Math.max(
    0,
    Math.ceil((new Date(expiryTimestamp).getTime() - authoritativeNow) / 1000)
  );
  const mins = Math.floor(remaining / 60);
  const secs = remaining % 60;
  return (
    <span className="font-mono text-amber-300">
      {mins}:{String(secs).padStart(2, "0")}
    </span>
  );
}

export function OpenTradesTable({
  trades,
  livePricesByAssetKey = {},
  onSelectTrade,
}: OpenTradesTableProps) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-xs">
        <thead>
          <tr className="border-b border-borderSubtle text-[11px] text-slate-500">
            <th className="py-2 pr-3 font-medium">Trade ID</th>
            <th className="py-2 pr-3 font-medium">Asset</th>
            <th className="py-2 pr-3 font-medium">Mode</th>
            <th className="py-2 pr-3 font-medium">Direction</th>
            <th className="py-2 pr-3 font-medium">Entry Price</th>
            <th className="py-2 pr-3 font-medium">Current / Indicative</th>
            <th className="py-2 pr-3 font-medium">Stake</th>
            <th className="py-2 pr-3 font-medium">Expiry</th>
            <th className="py-2 pr-3 font-medium">Remaining</th>
            <th className="py-2 font-medium">Status</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-borderSubtle/50">
          {trades.length === 0 ? (
            <tr>
              <td colSpan={10} className="py-6 text-center text-xs text-slate-500">
                No open trades for this account.
              </td>
            </tr>
          ) : (
            trades.map((t) => {
              const liveKey = `${t.asset_id}:${t.market_type}`;
              const currentPriceStr = livePricesByAssetKey[liveKey] ?? null;
              const entryNum = Number(t.entry_price);
              const currNum = currentPriceStr !== null ? Number(currentPriceStr) : null;

              let indicativeBadge: { text: string; cls: string } | null = null;
              if (currNum !== null && Number.isFinite(currNum)) {
                const diff = currNum - entryNum;
                const inMoney =
                  (t.direction === "CALL" && diff > 0) ||
                  (t.direction === "PUT" && diff < 0);
                const isTie = diff === 0;
                indicativeBadge = isTie
                  ? { text: "Tie (Indicative)", cls: "text-zinc-400" }
                  : inMoney
                  ? { text: "In Money (Indicative)", cls: "text-[#20C997]" }
                  : { text: "Out of Money (Indicative)", cls: "text-[#F05D5E]" };
              }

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
                  <td className="py-2 pr-3 font-mono font-semibold text-white">
                    {t.asset_symbol ?? `#${t.asset_id}`}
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
                    {entryNum.toFixed(5)}
                  </td>
                  <td className="py-2 pr-3 font-mono">
                    {currNum !== null ? (
                      <div>
                        <span className="text-white">{currNum.toFixed(5)}</span>
                        {indicativeBadge && (
                          <p className={`text-[10px] ${indicativeBadge.cls}`}>
                            {indicativeBadge.text}
                          </p>
                        )}
                      </div>
                    ) : (
                      <span className="text-zinc-500">—</span>
                    )}
                  </td>
                  <td className="py-2 pr-3 font-mono text-slate-200">
                    {Number(t.amount).toFixed(2)} {t.currency}
                  </td>
                  <td className="py-2 pr-3 text-slate-400">
                    {new Date(t.expiry_timestamp).toLocaleTimeString()}
                  </td>
                  <td className="py-2 pr-3">
                    <CountdownCell
                      expiryTimestamp={t.expiry_timestamp}
                      serverTime={t.server_time}
                    />
                  </td>
                  <td className="py-2">
                    <StatusBadge label={t.status} variant="warning" />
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
