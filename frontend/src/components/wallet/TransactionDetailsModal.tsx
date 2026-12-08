import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { FileText, X } from "lucide-react";
import { walletService } from "../../services/walletService";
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
  const ledgerQuery = useQuery({
    queryKey: ["tx-ledger", transaction?.id],
    queryFn: () => walletService.getTransactionLedger(transaction!.id),
    enabled: Boolean(transaction?.id),
    retry: false,
  });
  const txLedger = ledgerQuery.data;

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
              {txLedger?.journal && (
                <div className="col-span-2 space-y-2 rounded-xl border border-gold/20 bg-[#0c0c0c] p-3">
                  <div className="flex items-center justify-between">
                    <span className="font-semibold text-champagne">
                      Double-Entry Journal: {txLedger.journal.journal_reference}
                    </span>
                    <span className="font-mono text-[10px] text-[#20C997]">
                      {txLedger.journal.status}
                    </span>
                  </div>
                  <div className="grid gap-2 sm:grid-cols-2">
                    <div>
                      <p className="text-[10px] uppercase text-zinc-500">Debit Entries</p>
                      {txLedger.debit_entries.map((d) => (
                        <p key={d.id} className="font-mono text-[11px] text-zinc-200">
                          DR {d.account_code}: {Number(d.debit_amount).toFixed(2)} {d.currency_code}
                        </p>
                      ))}
                    </div>
                    <div>
                      <p className="text-[10px] uppercase text-zinc-500">Credit Entries</p>
                      {txLedger.credit_entries.map((c) => (
                        <p key={c.id} className="font-mono text-[11px] text-zinc-200">
                          CR {c.account_code}: {Number(c.credit_amount).toFixed(2)} {c.currency_code}
                        </p>
                      ))}
                    </div>
                  </div>
                </div>
              )}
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
