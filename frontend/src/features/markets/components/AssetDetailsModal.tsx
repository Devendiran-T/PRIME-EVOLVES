import { AnimatePresence, motion } from "framer-motion";
import { AlertTriangle, Clock, Globe, Star, X } from "lucide-react";
import { LoadingSkeleton } from "../../../components/common/LoadingSkeleton";
import { StatusBadge } from "../../../components/common/StatusBadge";
import type { Asset } from "../../../types/market";
import { useAssetDetail } from "../useMarkets";

interface AssetDetailsModalProps {
  asset: Asset | null;
  isFavorite: boolean;
  onClose: () => void;
  onToggleFavorite: (assetId: number) => void;
  onOpenTrade: (asset: Asset) => void;
}

const DAY_NAMES = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];

export function AssetDetailsModal({
  asset,
  isFavorite,
  onClose,
  onToggleFavorite,
  onOpenTrade,
}: AssetDetailsModalProps) {
  const detailQuery = useAssetDetail(asset?.id ?? null);
  const fullAsset = detailQuery.data ?? asset;

  const pct =
    fullAsset?.price_change_pct !== null &&
    fullAsset?.price_change_pct !== undefined
      ? Number(fullAsset.price_change_pct)
      : null;

  return (
    <AnimatePresence>
      {asset && fullAsset && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-50 flex items-center justify-end bg-black/65 backdrop-blur-sm"
        >
          <div className="fixed inset-0" onClick={onClose} aria-hidden="true" />
          <motion.aside
            role="dialog"
            aria-label={`Asset details for ${fullAsset.symbol}`}
            initial={{ x: 40, opacity: 0 }}
            animate={{ x: 0, opacity: 1 }}
            exit={{ x: 40, opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="relative z-10 flex h-full w-full max-w-md flex-col overflow-y-auto border-l border-gold/25 bg-[#101010] p-5 shadow-2xl"
          >
            <div className="flex items-start justify-between gap-3 border-b border-borderSubtle pb-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="font-mono text-lg font-bold text-white">
                    {fullAsset.symbol}
                  </h2>
                  <StatusBadge
                    label={fullAsset.market_type}
                    variant={fullAsset.market_type === "LIVE" ? "success" : "warning"}
                  />
                  <StatusBadge
                    label={fullAsset.status}
                    variant={fullAsset.is_tradable ? "success" : "danger"}
                  />
                </div>
                <p className="mt-1 text-xs text-textSecondary">
                  {fullAsset.display_name} · {fullAsset.category_name ?? fullAsset.category_code}
                  {fullAsset.exchange ? ` · ${fullAsset.exchange}` : ""}
                </p>
              </div>
              <button
                type="button"
                aria-label="Close asset details"
                onClick={onClose}
                className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary hover:border-gold/40 hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {detailQuery.isLoading && (
              <div className="mt-4">
                <LoadingSkeleton lines={4} />
              </div>
            )}

            <div className="mt-4 space-y-4 text-xs">
              {/* Price & Movement */}
              <div className="rounded-xl border border-borderSubtle bg-obsidianCard p-4">
                <p className="text-[11px] font-medium uppercase tracking-wider text-textSecondary">
                  Latest Market Valuation
                </p>
                <div className="mt-2 flex items-baseline justify-between">
                  <span className="font-mono text-2xl font-bold text-white">
                    {fullAsset.latest_price !== null && fullAsset.latest_price !== undefined
                      ? Number(fullAsset.latest_price).toFixed(fullAsset.price_precision)
                      : "Unavailable"}
                  </span>
                  {pct !== null ? (
                    <span
                      className={`font-mono text-sm font-semibold ${
                        pct >= 0 ? "text-emerald" : "text-crimson"
                      }`}
                    >
                      {pct >= 0 ? `+${pct.toFixed(2)}%` : `${pct.toFixed(2)}%`}
                    </span>
                  ) : (
                    <span className="text-[11px] text-textSecondary">
                      No movement data
                    </span>
                  )}
                </div>
                {fullAsset.price_unit && (
                  <p className="mt-1 text-[11px] text-textSecondary">
                    Unit: <span className="text-zinc-300">{fullAsset.price_unit}</span>
                  </p>
                )}
                {!fullAsset.is_tradable && (
                  <div className="mt-3 flex items-start gap-2 rounded-lg border border-amber-500/30 bg-amber-500/10 p-2.5 text-[11px] text-amber-200">
                    <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
                    <span>
                      {fullAsset.market_type === "OTC"
                        ? "Authorized OTC feed is currently unavailable. No fabricated quotes or LIVE price substitution."
                        : "Instrument trading or live feed is currently unavailable."}
                    </span>
                  </div>
                )}
              </div>

              {/* Provider & Update Metadata */}
              <div className="grid grid-cols-2 gap-2.5">
                <div className="rounded-xl border border-borderSubtle bg-obsidianCard p-3">
                  <p className="text-[10px] uppercase tracking-wider text-textSecondary">
                    Data Provider
                  </p>
                  <p className="mt-1 font-medium text-white">
                    {fullAsset.provider_name ?? fullAsset.primary_provider_code ?? "Unassigned"}
                  </p>
                  <p className="mt-0.5 text-[11px] text-textSecondary">
                    Feed status: {fullAsset.provider_status ?? "UNAVAILABLE"}
                  </p>
                </div>

                <div className="rounded-xl border border-borderSubtle bg-obsidianCard p-3">
                  <p className="text-[10px] uppercase tracking-wider text-textSecondary">
                    Last Updated
                  </p>
                  <p className="mt-1 font-mono text-white">
                    {fullAsset.last_data_update_at
                      ? new Date(fullAsset.last_data_update_at).toLocaleString()
                      : "Not synced yet"}
                  </p>
                  <p className="mt-0.5 text-[11px] text-textSecondary">
                    Tradable: {fullAsset.is_tradable ? "Yes" : "No"}
                  </p>
                </div>
              </div>

              {/* OHLC when supplied by provider */}
              {(fullAsset.open_price ||
                fullAsset.high_price ||
                fullAsset.low_price ||
                fullAsset.prev_close_price) && (
                <div className="rounded-xl border border-borderSubtle bg-obsidianCard p-4">
                  <p className="text-[11px] font-medium uppercase tracking-wider text-textSecondary">
                    Session Range
                  </p>
                  <div className="mt-2.5 grid grid-cols-2 gap-3 font-mono">
                    {fullAsset.open_price && (
                      <div>
                        <span className="text-[10px] text-textSecondary">Open</span>
                        <p className="text-white">
                          {Number(fullAsset.open_price).toFixed(fullAsset.price_precision)}
                        </p>
                      </div>
                    )}
                    {fullAsset.prev_close_price && (
                      <div>
                        <span className="text-[10px] text-textSecondary">Prev Close</span>
                        <p className="text-white">
                          {Number(fullAsset.prev_close_price).toFixed(fullAsset.price_precision)}
                        </p>
                      </div>
                    )}
                    {fullAsset.high_price && (
                      <div>
                        <span className="text-[10px] text-textSecondary">High</span>
                        <p className="text-emerald">
                          {Number(fullAsset.high_price).toFixed(fullAsset.price_precision)}
                        </p>
                      </div>
                    )}
                    {fullAsset.low_price && (
                      <div>
                        <span className="text-[10px] text-textSecondary">Low</span>
                        <p className="text-crimson">
                          {Number(fullAsset.low_price).toFixed(fullAsset.price_precision)}
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              )}

              {/* Trading Parameters */}
              <div className="rounded-xl border border-borderSubtle bg-obsidianCard p-4 space-y-2.5">
                <div className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-textSecondary">
                  <Globe className="h-3.5 w-3.5 text-champagne" />
                  <span>Trading Specification</span>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <span className="text-textSecondary">Pair / Currencies</span>
                    <p className="font-mono text-white">
                      {fullAsset.base_currency ?? "—"} / {fullAsset.quote_currency ?? "—"}
                    </p>
                  </div>
                  <div>
                    <span className="text-textSecondary">Payout Config</span>
                    <p className="font-mono font-semibold text-champagne">
                      {fullAsset.payout_percentage
                        ? `${Number(fullAsset.payout_percentage).toFixed(0)}%`
                        : "Unavailable"}
                    </p>
                  </div>
                  <div>
                    <span className="text-textSecondary">Trade Limits</span>
                    <p className="font-mono text-white">
                      ${Number(fullAsset.min_trade_amount).toFixed(0)} – $
                      {Number(fullAsset.max_trade_amount).toFixed(0)}
                    </p>
                  </div>
                  <div>
                    <span className="text-textSecondary">Precision</span>
                    <p className="font-mono text-white">
                      {fullAsset.price_precision} decimals
                    </p>
                  </div>
                </div>

                {fullAsset.supported_timeframes?.length > 0 && (
                  <div className="pt-1">
                    <span className="text-textSecondary">Supported Timeframes</span>
                    <div className="mt-1 flex flex-wrap gap-1.5">
                      {fullAsset.supported_timeframes.map((tf) => (
                        <span
                          key={tf}
                          className="rounded border border-borderSubtle bg-obsidian px-2 py-0.5 font-mono text-[10px] text-zinc-200"
                        >
                          {tf}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Sessions */}
              {fullAsset.sessions && fullAsset.sessions.length > 0 && (
                <div className="rounded-xl border border-borderSubtle bg-obsidianCard p-4">
                  <div className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wider text-textSecondary">
                    <Clock className="h-3.5 w-3.5 text-champagne" />
                    <span>Market Sessions (UTC)</span>
                  </div>
                  <div className="mt-2 space-y-1.5">
                    {fullAsset.sessions.map((s, idx) => (
                      <div
                        key={`${s.day_of_week}-${idx}`}
                        className="flex items-center justify-between font-mono text-[11px]"
                      >
                        <span className="text-zinc-300">
                          {DAY_NAMES[s.day_of_week] ?? `Day ${s.day_of_week}`}
                        </span>
                        <span className="text-textSecondary">
                          {s.is_24_7
                            ? "24/7 Continuous"
                            : `${s.open_time_utc.slice(0, 5)} – ${s.close_time_utc.slice(0, 5)} UTC`}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            <div className="mt-6 flex items-center gap-2 border-t border-borderSubtle pt-4">
              <button
                type="button"
                onClick={() => onToggleFavorite(fullAsset.id)}
                className={`inline-flex items-center justify-center gap-1.5 rounded-lg border px-3.5 py-2.5 text-xs font-semibold transition ${
                  isFavorite
                    ? "border-gold/50 bg-gold/15 text-champagne"
                    : "border-borderSubtle bg-obsidian text-zinc-300 hover:border-gold/40 hover:text-white"
                }`}
              >
                <Star className={`h-3.5 w-3.5 ${isFavorite ? "fill-current" : ""}`} />
                <span>{isFavorite ? "Saved" : "Favorite"}</span>
              </button>
              <button
                type="button"
                onClick={() => {
                  onOpenTrade(fullAsset);
                  onClose();
                }}
                className="flex-1 rounded-lg bg-gradient-to-r from-gold to-champagne px-4 py-2.5 text-xs font-bold text-[#050505] transition hover:brightness-110"
              >
                Open in Trading Terminal
              </button>
            </div>
          </motion.aside>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
