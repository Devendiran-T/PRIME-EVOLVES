import { useQuery } from "@tanstack/react-query";
import { X } from "lucide-react";
import { StatusBadge } from "../../../components/common/StatusBadge";
import { tradeService, type TradeRecord } from "../../../services/tradeService";

interface TradeDetailModalProps {
  trade: TradeRecord | null;
  onClose: () => void;
}

export function TradeDetailModal({ trade, onClose }: TradeDetailModalProps) {
  const detailQuery = useQuery({
    queryKey: ["demo-trade-detail", trade?.id],
    queryFn: () => tradeService.getDemoTradeDetail(trade!.id),
    enabled: Boolean(trade?.id),
    retry: false,
  });

  if (!trade) return null;

  const full = detailQuery.data;
  const viewTrade = full ?? trade;
  const pnl = viewTrade.profit_loss !== null ? Number(viewTrade.profit_loss) : null;
  const displayResult =
    viewTrade.result === "DRAW"
      ? "REFUNDED (DRAW)"
      : viewTrade.result ?? viewTrade.status;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      aria-labelledby="trade-detail-title"
    >
      <div className="max-h-[90vh] w-full max-w-2xl overflow-y-auto rounded-2xl border border-gold/30 bg-[#151515] p-6 text-xs shadow-2xl">
        <div className="flex items-start justify-between border-b border-[#292929] pb-3">
          <div>
            <div className="flex items-center gap-2">
              <h3 id="trade-detail-title" className="text-base font-bold text-white">
                Trade Execution Details
              </h3>
              <StatusBadge label="DEMO" variant="warning" />
            </div>
            <p className="mt-0.5 font-mono text-champagne">
              {viewTrade.public_trade_id}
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

        <dl className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-3">
          <div>
            <dt className="text-[#A3A3A3]">Instrument</dt>
            <dd className="mt-1 font-mono font-semibold text-white">
              {viewTrade.asset_symbol ?? `#${viewTrade.asset_id}`} ({viewTrade.market_type})
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Direction &amp; Result</dt>
            <dd className="mt-1 flex items-center gap-2">
              <StatusBadge
                label={viewTrade.direction}
                variant={viewTrade.direction === "CALL" ? "success" : "danger"}
              />
              <StatusBadge
                label={displayResult}
                variant={
                  viewTrade.result === "WIN"
                    ? "success"
                    : viewTrade.result === "LOSS"
                    ? "danger"
                    : "neutral"
                }
              />
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Market Data Source</dt>
            <dd className="mt-1 font-mono text-zinc-200">
              {full?.provider_name ?? `Provider #${viewTrade.provider_id}`}
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Entry Price</dt>
            <dd className="mt-1 font-mono text-white">
              {Number(viewTrade.entry_price).toFixed(5)}
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Settlement Price</dt>
            <dd className="mt-1 font-mono text-white">
              {viewTrade.settlement_price
                ? Number(viewTrade.settlement_price).toFixed(5)
                : "Pending"}
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Stake &amp; Payout</dt>
            <dd className="mt-1 font-mono text-white">
              {Number(viewTrade.amount).toFixed(2)} {viewTrade.currency} ·{" "}
              {Number(viewTrade.payout_percentage).toFixed(0)}%
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Net Profit / Loss</dt>
            <dd
              className={`mt-1 font-mono font-bold ${
                pnl !== null && pnl > 0
                  ? "text-[#20C997]"
                  : pnl !== null && pnl < 0
                  ? "text-[#F05D5E]"
                  : "text-white"
              }`}
            >
              {pnl !== null ? `${pnl > 0 ? "+" : ""}${pnl.toFixed(2)} ${viewTrade.currency}` : "—"}
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Entry Time (UTC)</dt>
            <dd className="mt-1 font-mono text-zinc-300">
              {new Date(viewTrade.entry_timestamp).toLocaleString()}
            </dd>
          </div>
          <div>
            <dt className="text-[#A3A3A3]">Expiry / Settlement</dt>
            <dd className="mt-1 font-mono text-zinc-300">
              {new Date(
                viewTrade.settlement_timestamp ?? viewTrade.expiry_timestamp
              ).toLocaleString()}
            </dd>
          </div>
        </dl>

        {/* Execution Timeline & Ledger References */}
        {full && (full.events.length > 0 || full.ledger_entries.length > 0) && (
          <div className="mt-5 grid gap-4 border-t border-[#292929] pt-4 sm:grid-cols-2">
            <div>
              <h4 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
                Execution Timeline
              </h4>
              <div className="space-y-1.5">
                {full.events.map((ev) => (
                  <div
                    key={ev.id}
                    className="flex items-center justify-between rounded-lg border border-[#242424] bg-[#0B0B0B] px-2.5 py-1.5"
                  >
                    <span className="font-mono text-[11px] text-white">
                      {ev.event_type}
                    </span>
                    <span className="text-[10px] text-zinc-400">
                      {new Date(ev.created_at).toLocaleTimeString()}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <h4 className="mb-2 text-[11px] font-semibold uppercase tracking-wider text-zinc-400">
                Ledger References
              </h4>
              {full.ledger_entries.length === 0 ? (
                <p className="text-[11px] text-zinc-500">No ledger movements recorded.</p>
              ) : (
                <div className="space-y-1.5">
                  {full.ledger_entries.map((le) => (
                    <div
                      key={le.id}
                      className="rounded-lg border border-[#242424] bg-[#0B0B0B] px-2.5 py-1.5"
                    >
                      <div className="flex items-center justify-between">
                        <span className="font-mono text-[10px] font-semibold text-champagne">
                          {le.display_type}
                        </span>
                        <span
                          className={`font-mono font-bold ${
                            Number(le.amount) >= 0 ? "text-[#20C997]" : "text-[#F05D5E]"
                          }`}
                        >
                          {Number(le.amount) >= 0 ? "+" : ""}
                          {Number(le.amount).toFixed(2)}
                        </span>
                      </div>
                      <p className="mt-0.5 truncate font-mono text-[10px] text-zinc-500">
                        Ref: {le.reference_id} · {Number(le.balance_before).toFixed(2)} →{" "}
                        {Number(le.balance_after).toFixed(2)}
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}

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
