import { StatusBadge } from "./StatusBadge";

export type TransactionStatusLabel =
  | "Pending"
  | "Processing"
  | "Completed"
  | "Failed"
  | "Rejected"
  | "Cancelled";

interface TransactionCardProps {
  reference: string;
  typeLabel: string;
  amount: string;
  currency: string;
  status: string;
  timestamp: string;
  description?: string | null;
}

function getStatusVariant(status: string) {
  const normalized = status.toUpperCase();
  if (normalized === "COMPLETED") return "success";
  if (normalized === "PENDING" || normalized === "PROCESSING") return "warning";
  if (normalized === "FAILED" || normalized === "REJECTED") return "danger";
  return "neutral";
}

export function TransactionCard({
  reference,
  typeLabel,
  amount,
  currency,
  status,
  timestamp,
  description,
}: TransactionCardProps) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-xl border border-borderSubtle bg-obsidianCard p-4 transition-colors hover:border-gold/30">
      <div className="min-w-0">
        <div className="flex items-center gap-2">
          <span className="font-mono text-xs font-bold text-white">
            {reference}
          </span>
          <StatusBadge label={status} variant={getStatusVariant(status)} />
        </div>
        <p className="mt-1 text-xs font-medium text-champagne">{typeLabel}</p>
        {description && (
          <p className="mt-0.5 truncate text-[11px] text-textSecondary">
            {description}
          </p>
        )}
      </div>
      <div className="shrink-0 text-right">
        <p className="font-mono text-sm font-bold text-white">
          {amount} {currency}
        </p>
        <p className="mt-0.5 font-mono text-[10px] text-textSecondary">
          {new Date(timestamp).toLocaleString()}
        </p>
      </div>
    </div>
  );
}
