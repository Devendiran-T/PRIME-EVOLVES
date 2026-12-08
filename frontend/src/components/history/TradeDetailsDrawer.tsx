import { X } from "lucide-react";
import { StatusBadge } from "../common/StatusBadge";
import type { TradeHistoryItem } from "../../services/historyService";

interface TradeDetailsDrawerProps {
  trade: TradeHistoryItem | null;
  onClose: () => void;
}

export function TradeDetailsDrawer({ trade, onClose }: TradeDetailsDrawerProps) {
  if (!trade) return null;

  const pnl = trade.profit_loss !== null ? Number(trade.profit_loss) : null;

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-xs"
      role="dialog"
      aria-label="Trade Details"
    >
      <div className="h-full w-full max-w-md overflow-y-auto border-l border-borderSubtle bg-[#0B0F17] p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-borderSubtle pb-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-gold">
              Trade Execution Receipt
            </p>
            <h3 className="mt-0.5 font-mono text-sm font-semibold text-white">
              {trade.public_trade_id}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close trade details"
            className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-4 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-textSecondary">Result / Status</span>
            <StatusBadge
              label={trade.result ?? trade.status}
              variant={
                trade.result === "WIN"
                  ? "success"
                  : trade.result === "LOSS"
                    ? "danger"
                    : "warning"
              }
            />
          </div>

          <div className="space-y-2 rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5">
            <div className="flex justify-between">
              <span className="text-textSecondary">Instrument</span>
              <span className="font-semibold text-white">
                {trade.asset_symbol} ({trade.asset_class})
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Market Mode / Account</span>
              <span className="text-white">
                {trade.market_type} • {trade.account_type}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Provider</span>
              <span className="font-mono text-textSecondary">{trade.provider_code}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Direction</span>
              <span
                className={`font-bold ${
                  trade.direction === "CALL" ? "text-emerald-400" : "text-rose-400"
                }`}
              >
                {trade.direction}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Investment / Payout</span>
              <span className="font-mono text-white">
                ${Number(trade.amount).toFixed(2)} ({Number(trade.payout_percentage).toFixed(0)}%)
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Entry Price</span>
              <span className="font-mono text-white">
                {Number(trade.entry_price).toFixed(5)}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Exit Price</span>
              <span className="font-mono text-white">
                {trade.exit_price !== null
                  ? Number(trade.exit_price).toFixed(5)
                  : "Pending"}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Profit / Loss</span>
              <span
                className={`font-mono font-semibold ${
                  pnl === null
                    ? "text-textSecondary"
                    : pnl >= 0
                      ? "text-emerald-400"
                      : "text-rose-400"
                }`}
              >
                {pnl === null
                  ? "Pending"
                  : `${pnl >= 0 ? "+" : ""}$${pnl.toFixed(2)} ${trade.currency}`}
              </span>
            </div>
          </div>

          {trade.events && trade.events.length > 0 && (
            <div>
              <p className="mb-2 font-semibold text-white">Execution Timeline</p>
              <div className="space-y-2">
                {trade.events.map((ev, idx) => (
                  <div
                    key={`${ev.event_type}-${idx}`}
                    className="rounded-lg border border-borderSubtle bg-obsidianPanel px-3 py-2"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-white">{ev.event_type}</span>
                      <span className="text-[10px] text-textSecondary">
                        {new Date(ev.created_at).toLocaleTimeString()}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
