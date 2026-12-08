import { CreditCard, Landmark, Coins, Wallet } from "lucide-react";
import type { PaymentMethod } from "../../services/depositService";

interface PaymentMethodCardProps {
  method: PaymentMethod;
  selected: boolean;
  onSelect: (methodCode: string) => void;
}

function getMethodIcon(type: string) {
  switch (type) {
    case "CARD":
      return <CreditCard className="h-4 w-4 text-gold" />;
    case "BANK_TRANSFER":
      return <Landmark className="h-4 w-4 text-gold" />;
    case "CRYPTO":
      return <Coins className="h-4 w-4 text-gold" />;
    default:
      return <Wallet className="h-4 w-4 text-gold" />;
  }
}

export function PaymentMethodCard({
  method,
  selected,
  onSelect,
}: PaymentMethodCardProps) {
  const feeLabel =
    Number(method.fee_value) === 0
      ? "0% Fee"
      : method.fee_type === "FLAT"
        ? `$${Number(method.fee_value).toFixed(2)} Flat`
        : `${Number(method.fee_value).toFixed(2)}% Fee`;

  return (
    <button
      type="button"
      onClick={() => onSelect(method.method_code)}
      aria-pressed={selected}
      className={`rounded-xl border p-3.5 text-left transition ${
        selected
          ? "border-gold/70 bg-gold/10 shadow-[0_0_0_1px_rgba(212,175,55,0.3)]"
          : "border-borderSubtle bg-obsidianPanel hover:border-gold/35"
      }`}
    >
      <div className="flex items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          {getMethodIcon(method.method_type)}
          <span className="text-xs font-semibold text-white">
            {method.display_name}
          </span>
        </div>
        <span className="rounded bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-amber-300">
          {method.environment}
        </span>
      </div>
      <div className="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-[11px] text-textSecondary">
        <span>{method.processing_time_label}</span>
        <span>•</span>
        <span>{feeLabel}</span>
        <span>•</span>
        <span>
          ${Number(method.min_amount).toLocaleString()}–$
          {Number(method.max_amount).toLocaleString()}
        </span>
      </div>
    </button>
  );
}
