import { Search } from "lucide-react";
import type { WalletFilterScope } from "../../types/wallet";

interface TransactionFiltersProps {
  scope: WalletFilterScope;
  status: string;
  search: string;
  dateFrom: string;
  dateTo: string;
  onScopeChange: (scope: WalletFilterScope) => void;
  onStatusChange: (status: string) => void;
  onSearchChange: (search: string) => void;
  onDateFromChange: (val: string) => void;
  onDateToChange: (val: string) => void;
}

const SCOPE_OPTIONS: { value: WalletFilterScope; label: string }[] = [
  { value: "ALL", label: "All" },
  { value: "CREDITS", label: "Credits" },
  { value: "DEBITS", label: "Debits" },
  { value: "TRADE_ACTIVITY", label: "Trade Activity" },
  { value: "PROFIT", label: "Profit" },
  { value: "LOSS", label: "Loss" },
];

export function TransactionFilters({
  scope,
  status,
  search,
  dateFrom,
  dateTo,
  onScopeChange,
  onStatusChange,
  onSearchChange,
  onDateFromChange,
  onDateToChange,
}: TransactionFiltersProps) {
  return (
    <div className="space-y-3 rounded-2xl border border-gold/20 bg-[#151515] p-4">
      <div className="flex flex-wrap items-center gap-2">
        {SCOPE_OPTIONS.map((opt) => {
          const active = scope === opt.value;
          return (
            <button
              key={opt.value}
              type="button"
              onClick={() => onScopeChange(opt.value)}
              className={`rounded-full px-3.5 py-1.5 text-xs font-semibold transition ${
                active
                  ? "bg-gradient-to-r from-gold to-champagne text-black"
                  : "border border-white/10 bg-white/[0.03] text-zinc-300 hover:border-gold/40 hover:text-white"
              }`}
            >
              {opt.label}
            </button>
          );
        })}
      </div>

      <div className="grid grid-cols-1 gap-3 md:grid-cols-4">
        <div className="relative md:col-span-2">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-zinc-500" />
          <input
            type="text"
            value={search}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search by Transaction ID, type, description, or trade ID..."
            className="w-full rounded-xl border border-white/10 bg-[#0b0b0b] py-2 pl-9 pr-3 text-xs text-white placeholder:text-zinc-500 focus:border-gold focus:outline-none"
          />
        </div>

        <select
          aria-label="Filter by status"
          value={status}
          onChange={(e) => onStatusChange(e.target.value)}
          className="rounded-xl border border-white/10 bg-[#0b0b0b] px-3 py-2 text-xs text-white focus:border-gold focus:outline-none"
        >
          <option value="">All Statuses</option>
          <option value="COMPLETED">Completed</option>
          <option value="PENDING">Pending</option>
          <option value="FAILED">Failed</option>
          <option value="REVERSED">Reversed</option>
        </select>

        <div className="grid grid-cols-2 gap-2">
          <input
            type="date"
            aria-label="Date from"
            value={dateFrom}
            onChange={(e) => onDateFromChange(e.target.value)}
            className="rounded-xl border border-white/10 bg-[#0b0b0b] px-2.5 py-2 text-xs text-white focus:border-gold focus:outline-none"
          />
          <input
            type="date"
            aria-label="Date to"
            value={dateTo}
            onChange={(e) => onDateToChange(e.target.value)}
            className="rounded-xl border border-white/10 bg-[#0b0b0b] px-2.5 py-2 text-xs text-white focus:border-gold focus:outline-none"
          />
        </div>
      </div>
    </div>
  );
}
