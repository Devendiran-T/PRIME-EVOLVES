import { ChevronLeft, ChevronRight, Eye } from "lucide-react";
import type { WalletTransaction, WalletTransactionListResponse } from "../../types/wallet";

interface TransactionTableProps {
  data?: WalletTransactionListResponse;
  currency?: string;
  isLoading: boolean;
  page: number;
  onPageChange: (page: number) => void;
  onSelectTransaction: (tx: WalletTransaction) => void;
}

export function TransactionTable({
  data,
  currency = "USD",
  isLoading,
  page,
  onPageChange,
  onSelectTransaction,
}: TransactionTableProps) {
  if (isLoading) {
    return (
      <div className="space-y-2 rounded-2xl border border-gold/15 bg-[#151515] p-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-12 animate-pulse rounded-xl bg-white/5" />
        ))}
      </div>
    );
  }

  const items = data?.items ?? [];
  const totalPages = data?.total_pages ?? 1;
  const total = data?.total ?? 0;

  if (items.length === 0) {
    return (
      <div className="rounded-2xl border border-gold/20 bg-[#151515] p-8 text-center">
        <p className="text-sm font-medium text-white">No ledger transactions found</p>
        <p className="mt-1 text-xs text-zinc-400">
          Adjust your filters or place a simulated demo trade to record ledger activity.
        </p>
      </div>
    );
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-gold/20 bg-[#151515]">
      {/* Desktop Table */}
      <div className="hidden overflow-x-auto md:block">
        <table className="w-full text-left text-xs">
          <thead className="border-b border-white/10 bg-[#101010] text-[11px] uppercase tracking-wider text-zinc-400">
            <tr>
              <th className="px-4 py-3">Transaction ID</th>
              <th className="px-4 py-3">Date & Time</th>
              <th className="px-4 py-3">Type</th>
              <th className="px-4 py-3">Description</th>
              <th className="px-4 py-3 text-right">Amount</th>
              <th className="px-4 py-3 text-right">Balance After</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {items.map((tx) => {
              const amt = Number(tx.amount);
              const positive = amt >= 0;
              return (
                <tr
                  key={tx.id}
                  className="transition hover:bg-white/[0.03]"
                >
                  <td className="px-4 py-3 font-mono font-semibold text-champagne">
                    {tx.transaction_reference}
                  </td>
                  <td className="px-4 py-3 font-mono text-zinc-400">
                    {new Date(tx.created_at).toLocaleString()}
                  </td>
                  <td className="px-4 py-3 font-medium text-white">
                    {tx.transaction_type.replace(/_/g, " ")}
                  </td>
                  <td className="max-w-xs truncate px-4 py-3 text-zinc-300">
                    {tx.description}
                  </td>
                  <td
                    className={`px-4 py-3 text-right font-mono font-semibold ${
                      positive ? "text-[#20C997]" : "text-[#F05D5E]"
                    }`}
                  >
                    {positive ? "+" : ""}
                    {amt.toFixed(2)} {currency}
                  </td>
                  <td className="px-4 py-3 text-right font-mono text-white">
                    ${Number(tx.new_balance).toFixed(2)}
                  </td>
                  <td className="px-4 py-3">
                    <span className="rounded-full border border-[#20C997]/30 bg-[#20C997]/10 px-2.5 py-0.5 text-[10px] font-semibold text-[#20C997]">
                      {tx.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      type="button"
                      onClick={() => onSelectTransaction(tx)}
                      className="inline-flex items-center gap-1 rounded-full border border-gold/30 bg-gold/10 px-3 py-1 text-[11px] font-semibold text-champagne transition hover:bg-gold/20"
                    >
                      <Eye className="h-3 w-3" />
                      Details
                    </button>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Mobile Card List */}
      <div className="divide-y divide-white/10 md:hidden">
        {items.map((tx) => {
          const amt = Number(tx.amount);
          const positive = amt >= 0;
          return (
            <div key={tx.id} className="space-y-2 p-4 text-xs">
              <div className="flex items-center justify-between">
                <span className="font-mono font-semibold text-champagne">
                  {tx.transaction_reference}
                </span>
                <span
                  className={`font-mono font-bold ${
                    positive ? "text-[#20C997]" : "text-[#F05D5E]"
                  }`}
                >
                  {positive ? "+" : ""}
                  {amt.toFixed(2)} {currency}
                </span>
              </div>
              <p className="font-medium text-white">
                {tx.transaction_type.replace(/_/g, " ")}
              </p>
              <p className="text-zinc-400">{tx.description}</p>
              <div className="flex items-center justify-between pt-1">
                <span className="font-mono text-[11px] text-zinc-500">
                  Bal: ${Number(tx.new_balance).toFixed(2)}
                </span>
                <button
                  type="button"
                  onClick={() => onSelectTransaction(tx)}
                  className="rounded-full border border-gold/30 bg-gold/10 px-3 py-1 text-[11px] font-semibold text-champagne"
                >
                  Details
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Pagination */}
      <div className="flex items-center justify-between border-t border-white/10 bg-[#101010] px-4 py-3 text-xs text-zinc-400">
        <span>
          Page {page} of {totalPages} ({total} total)
        </span>
        <div className="flex items-center gap-2">
          <button
            type="button"
            disabled={page <= 1}
            onClick={() => onPageChange(page - 1)}
            className="inline-flex items-center gap-1 rounded-full border border-white/10 px-3 py-1 text-zinc-200 hover:border-gold/40 disabled:opacity-40"
          >
            <ChevronLeft className="h-3.5 w-3.5" />
            Prev
          </button>
          <button
            type="button"
            disabled={page >= totalPages}
            onClick={() => onPageChange(page + 1)}
            className="inline-flex items-center gap-1 rounded-full border border-white/10 px-3 py-1 text-zinc-200 hover:border-gold/40 disabled:opacity-40"
          >
            Next
            <ChevronRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
