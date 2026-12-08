import { Gift, ShieldCheck } from "lucide-react";
import type { BonusBalance } from "../../services/promotionsService";

interface BonusBalanceCardProps {
  balance: BonusBalance | null;
}

export function BonusBalanceCard({ balance }: BonusBalanceCardProps) {
  const active = Number(balance?.active_bonus_balance ?? 0);
  const locked = Number(balance?.locked_bonus_balance ?? 0);
  const expired = Number(balance?.expired_bonus_balance ?? 0);
  const total = Number(balance?.total_promotional_credits ?? 0);
  const currency = balance?.currency ?? "USD";

  return (
    <div className="rounded-2xl border border-gold/30 bg-gradient-to-br from-obsidianCard via-obsidianPanel to-obsidianSecondary p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-gold">
            Sandbox Promotional Bonus Balance
          </p>
          <p className="mt-2 font-mono text-2xl font-bold text-white sm:text-3xl">
            ${active.toFixed(2)}{" "}
            <span className="text-sm font-semibold text-champagne">
              {currency}
            </span>
          </p>
        </div>
        <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-gold/30 bg-gold/10 text-gold">
          <Gift className="h-5 w-5" />
        </div>
      </div>

      <div className="mt-4 grid grid-cols-3 gap-2 border-t border-borderSubtle pt-3 text-xs">
        <div>
          <p className="text-[10px] text-textSecondary">Total Issued</p>
          <p className="font-mono font-semibold text-white">${total.toFixed(2)}</p>
        </div>
        <div>
          <p className="text-[10px] text-textSecondary">Locked</p>
          <p className="font-mono font-semibold text-amber-300">
            ${locked.toFixed(2)}
          </p>
        </div>
        <div>
          <p className="text-[10px] text-textSecondary">Expired</p>
          <p className="font-mono font-semibold text-rose-300">
            ${expired.toFixed(2)}
          </p>
        </div>
      </div>

      <p className="mt-3 flex items-center gap-1.5 text-[11px] text-textSecondary">
        <ShieldCheck className="h-3.5 w-3.5 text-emerald-400 shrink-0" />
        Non-withdrawable sandbox credits — strictly separate from cash &amp; demo
        wallets.
      </p>
    </div>
  );
}
