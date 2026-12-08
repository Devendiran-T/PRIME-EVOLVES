import { Globe, Landmark, Smartphone, Wallet } from "lucide-react";
import type { PayoutMethod } from "../../services/withdrawalService";

interface WithdrawalMethodSelectorProps {
  methods: PayoutMethod[];
  selectedMethodCode: string;
  onSelect: (methodCode: string) => void;
}

function getCategoryIcon(category: string) {
  switch (category) {
    case "BANK_TRANSFER":
      return <Landmark className="h-4 w-4 text-gold" />;
    case "UPI":
      return <Smartphone className="h-4 w-4 text-gold" />;
    case "INTERNATIONAL_BANK":
      return <Globe className="h-4 w-4 text-gold" />;
    default:
      return <Wallet className="h-4 w-4 text-gold" />;
  }
}

export function WithdrawalMethodSelector({
  methods,
  selectedMethodCode,
  onSelect,
}: WithdrawalMethodSelectorProps) {
  return (
    <div className="grid gap-3 sm:grid-cols-2">
      {methods.map((method) => {
        const feeCfg = method.fee_configuration || {};
        const feeLabel =
          feeCfg.type === "PERCENT"
            ? `${Number(feeCfg.value ?? 0).toFixed(2)}% Fee`
            : `$${Number(feeCfg.value ?? 0).toFixed(2)} Flat`;
        const selected = method.method_code === selectedMethodCode;

        return (
          <button
            key={method.method_code}
            type="button"
            aria-pressed={selected}
            onClick={() => onSelect(method.method_code)}
            className={`rounded-xl border p-3.5 text-left transition ${
              selected
                ? "border-gold/70 bg-gold/10 shadow-[0_0_0_1px_rgba(212,175,55,0.3)]"
                : "border-borderSubtle bg-obsidianPanel hover:border-gold/35"
            }`}
          >
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2">
                {getCategoryIcon(method.category)}
                <span className="text-xs font-semibold text-white">
                  {method.method_name}
                </span>
              </div>
              <span className="rounded bg-amber-500/15 px-1.5 py-0.5 text-[10px] font-semibold text-amber-300">
                {method.environment}
              </span>
            </div>
            <div className="mt-2 flex flex-wrap items-center gap-x-2 text-[11px] text-textSecondary">
              <span>{method.processing_time}</span>
              <span>•</span>
              <span>{feeLabel}</span>
              <span>•</span>
              <span>
                ${Number(method.minimum_amount).toLocaleString()}–$
                {Number(method.maximum_amount).toLocaleString()}
              </span>
            </div>
          </button>
        );
      })}
    </div>
  );
}
