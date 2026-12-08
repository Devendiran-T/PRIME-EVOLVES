import { useState } from "react";
import { Ticket } from "lucide-react";
import { PrimaryButton } from "../common/PrimaryButton";

interface PromotionalCodeInputProps {
  busy: boolean;
  onApply: (code: string) => void;
}

export function PromotionalCodeInput({
  busy,
  onApply,
}: PromotionalCodeInputProps) {
  const [code, setCode] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!code.trim()) return;
    onApply(code.trim().toUpperCase());
  };

  return (
    <form onSubmit={handleSubmit} className="space-y-2">
      <div className="flex flex-col gap-3 sm:flex-row">
        <input
          type="text"
          aria-label="Promo code"
          placeholder="Enter promo code (e.g. PRIMEWELCOME)"
          value={code}
          onChange={(e) => setCode(e.target.value)}
          className="flex-1 rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 font-mono text-xs uppercase text-white placeholder:text-textSecondary focus:border-gold focus:outline-none"
        />
        <PrimaryButton
          type="submit"
          disabled={busy || !code.trim()}
          icon={<Ticket className="h-3.5 w-3.5" />}
        >
          {busy ? "Applying..." : "Apply Code"}
        </PrimaryButton>
      </div>
      <p className="text-[11px] text-textSecondary">
        Codes are validated server-side against usage limits and expiry windows.
      </p>
    </form>
  );
}
