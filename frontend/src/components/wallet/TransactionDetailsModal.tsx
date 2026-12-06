import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { FileText, X } from "lucide-react";
import type { WalletTransaction } from "../../types/wallet";

interface TransactionDetailsModalProps {
  transaction: WalletTransaction | null;
  currency?: string;
  onClose: () => void;
}

export function TransactionDetailsModal({
  transaction,
  currency = "USD",
  onClose,
}: TransactionDetailsModalProps) {
  const prefersReducedMotion = useReducedMotion();

  return (
    <AnimatePresence>
      {transaction && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
          role="dialog"
          aria-modal="true"
          aria-labelledby="tx-detail-title"
        >
          <motion.div
            initial={prefersReducedMotion ? false : { opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={prefersReducedMotion ? undefined : { opacity: 0, scale: 0.96 }}
            className="w-full max-w-lg rounded-2xl border border-gold/30 bg-[#151515] p-6 shadow-2xl"
          >
            <div className="flex items-start justify-between gap-4 border-b border-white/10 pb-4">
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-gold/25 bg-gold/10 text-gold">
                  <FileText className="h-5 w-5" />
                </span>
                <div>
                  <h2
                    id="tx-detail-title"
                    className="text-base font-bold text-white"
                  >
                    Transaction Details
                  </h2>
                  <p className="font-mono text-xs text-champagne">
                    {transaction.transaction_reference}
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={onClose}
                className="rounded-lg p-1 text-zinc-400 hover:bg-white/5 hover:text-white"
                aria-label="Close transaction details"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <dl className="mt-4 grid grid-cols-2 gap-4 text-xs">
              <div>
                <dt className="text-zinc-500">Transaction Type</dt>
                <dd className="mt-1 font-semibold text-white">
                  {transaction.transaction_type.replace(/_/g, " ")}
                </dd>
              </div>
              <div>
                <dt className="text-zinc-500">Status</dt>
                <dd className="mt-1 font-semibold text-[#20C997]">
                  {transaction.status}
                </dd>
              </div>
              <div>
                <dt className="text-zinc-500">Amount</dt>
                <dd
                  className={`mt-1 font-mono text-sm font-bold ${
                    Number(transaction.amount) >= 0
                      ? "text-[#20C997]"
                      : "text-[#F05D5E]"
                  }`}
                >
                  {Number(transaction.amount) >= 0 ? "+" : ""}
                  {Number(transaction.amount).toFixed(2)} {currency}
                </dd>
              </div>
              <div>
                <dt className="text-zinc-500">Timestamp (UTC)</dt>
                <dd className="mt-1 font-mono text-zinc-200">
                  {new Date(transaction.created_at).toLocaleString()}
                </dd>
              </div>
              <div>
                <dt className="text-zinc-500">Previous Balance</dt>
                <dd className="mt-1 font-mono text-zinc-200">
                  ${Number(transaction.previous_balance).toFixed(2)}
                </dd>
              </div>
              <div>
                <dt className="text-zinc-500">Updated Balance</dt>
                <dd className="mt-1 font-mono font-semibold text-white">
                  ${Number(transaction.new_balance).toFixed(2)}
                </dd>
              </div>
              <div>
                <dt className="text-zinc-500">Associated Trade ID</dt>
                <dd className="mt-1 font-mono text-zinc-200">
                  {transaction.related_trade_id ?? "—"}
                </dd>
              </div>
              <div>
                <dt className="text-zinc-500">Audit Reference</dt>
                <dd className="mt-1 font-mono text-zinc-400">
                  #{transaction.id} · {transaction.transaction_reference}
                </dd>
              </div>
              <div className="col-span-2">
                <dt className="text-zinc-500">Description</dt>
                <dd className="mt-1 rounded-xl border border-white/5 bg-[#0c0c0c] p-3 text-zinc-200">
                  {transaction.description}
                </dd>
              </div>
            </dl>

            <div className="mt-6 flex justify-end">
              <button
                type="button"
                onClick={onClose}
                className="rounded-full border border-gold/30 bg-gold/10 px-5 py-2 text-xs font-semibold text-champagne hover:bg-gold/20"
              >
                Close
              </button>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
