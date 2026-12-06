import { X } from "lucide-react";
import { StatusBadge } from "../../../components/common/StatusBadge";
import type { TradeRecord } from "../../../services/tradeService";

interface TradeDetailModalProps {
  trade: TradeRecord | null;
  onClose: () => void;
}

export function TradeDetailModal({ trade, onClose }: TradeDetailModalProps) {
  if (!trade) return null;

  const pnl = trade.profit_loss !== null ? Number(trade.profit_loss) : null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="trade-detail-title"
    >
      <div className="w-full max-w-lg rounded-2xl border border-gold/30 bg-[#151515] p-6 text-xs shadow-2xl">
        <div className="flex items-start justify-between border-b border-[#292929] pb-3">
          <div>
            <h3 id="trade-detail-title" className="text-base font-bold text-white">
              Trade Execution Details
            </h3>
            <p className="mt-0.5 font-mono text-champagne">
              {trade.public_trade_id}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close trade detail"
            className="rounded-lg p-1 text-zinc-400 hover:bg-white/5 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <dl className="mt-4 grid grid-cols-2 gap-4">
          <div>
            <dt className="text-[#A3A3A3]">Instrument</dt>
            <dd className="mt-1 font-mono font-semibold text-white">
              {trade.asset_symbol ?? `#${trade.asset_id}`} ({trade.market_type})
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Direction &amp; Status</dt>
            <dd className="mt-1 flex items-center gap-2">
              <StatusBadge
                label={trade.direction}
                variant={trade.direction === "CALL" ? "success" : "danger"}
              />
              <StatusBadge
                label={trade.result ?? trade.status}
                variant={
                  trade.result === "WIN"
                    ? "success"
                    : trade.result === "LOSS"
                    ? "danger"
                    : "neutral"
                }
              />
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Entry Price</dt>
            <dd className="mt-1 font-mono text-white">
              {Number(trade.entry_price).toFixed(5)}
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Settlement Price</dt>
            <dd className="mt-1 font-mono text-white">
              {trade.settlement_price
                ? Number(trade.settlement_price).toFixed(5)
                : "Pending"}
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Trade Amount</dt>
            <dd className="mt-1 font-mono text-white">
              {Number(trade.amount).toFixed(2)} {trade.currency}
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Payout &amp; P&amp;L</dt>
            <dd
              className={`mt-1 font-mono font-bold ${
                pnl !== null && pnl > 0
                  ? "text-[#20C997]"
                  : pnl !== null && pnl < 0
                  ? "text-[#F05D5E]"
                  : "text-white"
              }`}
            >
              {Number(trade.payout_percentage).toFixed(0)}% ·{" "}
              {pnl !== null ? `${pnl > 0 ? "+" : ""}${pnl.toFixed(2)}` : "—"}
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Entry Time (UTC)</dt>
            <dd className="mt-1 font-mono text-zinc-300">
              {new Date(trade.entry_timestamp).toLocaleString()}
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Expiry Time (UTC)</dt>
            <dd className="mt-1 font-mono text-zinc-300">
              {new Date(trade.expiry_timestamp).toLocaleString()}
            </dd>
          </div>
        </dl>

        <div className="mt-5 flex justify-end">
          <button
            type="button"
            onClick={onClose}
            className="rounded-full border border-gold/30 bg-gold/10 px-5 py-1.5 text-xs font-semibold text-champagne hover:bg-gold/20"
          >
            Close
          </button>
        </div>
      </div>
    </div>
  );
}
