import type { ReactNode } from "react";
import { StatusBadge } from "./StatusBadge";

interface BalanceCardProps {
  label: string;
  amount: string;
  currency?: string;
  mode?: "DEMO" | "REAL" | "SANDBOX";
  subtitle?: string;
  actions?: ReactNode;
}

export function BalanceCard({
  label,
  amount,
  currency = "USD",
  mode = "DEMO",
  subtitle,
  actions,
}: BalanceCardProps) {
  return (
    <div className="rounded-2xl border border-gold/25 bg-gradient-to-br from-obsidianCard via-obsidianPanel to-obsidianSecondary p-5 transition-all duration-200 hover:border-gold/45">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-wider text-textSecondary">
            {label}
          </p>
          <p className="mt-2 font-mono text-2xl font-bold tracking-tight text-white sm:text-3xl">
            {amount}{" "}
            <span className="text-sm font-semibold text-champagne">
              {currency}
            </span>
          </p>
          {subtitle && (
            <p className="mt-1.5 text-xs text-textSecondary">{subtitle}</p>
          )}
        </div>
        <StatusBadge
          label={mode === "DEMO" ? "DEMO ACCOUNT" : "REAL ACCOUNT"}
          variant={mode === "DEMO" ? "gold" : "success"}
        />
      </div>
      {actions && (
        <div className="mt-4 flex flex-wrap gap-2 border-t border-borderSubtle pt-3">
          {actions}
        </div>
      )}
    </div>
  );
}
