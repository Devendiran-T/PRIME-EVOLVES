import { CheckCircle2, Plus, ShieldAlert, Trash2 } from "lucide-react";
import { StatusBadge } from "../common/StatusBadge";
import type { PayoutDestination } from "../../services/withdrawalService";

interface PayoutDestinationSelectorProps {
  destinations: PayoutDestination[];
  selectedDestinationId: number | null;
  onSelect: (id: number) => void;
  onAddNew: () => void;
  onVerify: (id: number) => void;
  onDelete: (id: number) => void;
  busy: boolean;
}

export function PayoutDestinationSelector({
  destinations,
  selectedDestinationId,
  onSelect,
  onAddNew,
  onVerify,
  onDelete,
  busy,
}: PayoutDestinationSelectorProps) {
  return (
    <div className="space-y-3">
      <div className="flex items-center justify-between">
        <span className="text-xs font-medium text-textSecondary">
          Saved Payout Destinations
        </span>
        <button
          type="button"
          onClick={onAddNew}
          className="inline-flex items-center gap-1 rounded-lg border border-gold/40 bg-gold/10 px-2.5 py-1 text-xs font-semibold text-champagne hover:bg-gold/20"
        >
          <Plus className="h-3.5 w-3.5" />
          Add Destination
        </button>
      </div>

      {destinations.length === 0 ? (
        <div className="rounded-xl border border-dashed border-borderSubtle bg-obsidianPanel p-4 text-xs text-textSecondary">
          No payout destinations saved for this method yet. Click{" "}
          <span className="font-semibold text-white">Add Destination</span> to register
          a masked sandbox bank, UPI, or wallet destination.
        </div>
      ) : (
        <div className="space-y-2">
          {destinations.map((dest) => {
            const selected = dest.id === selectedDestinationId;
            const verified = dest.verification_status === "VERIFIED";
            return (
              <div
                key={dest.id}
                className={`rounded-xl border p-3 transition ${
                  selected
                    ? "border-gold/70 bg-gold/10"
                    : "border-borderSubtle bg-obsidianPanel"
                }`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <button
                    type="button"
                    onClick={() => onSelect(dest.id)}
                    className="text-left flex-1"
                  >
                    <p className="text-xs font-semibold text-white">
                      {dest.masked_destination}
                    </p>
                    <p className="mt-0.5 text-[11px] text-textSecondary">
                      {dest.account_holder_name} • {dest.country} • {dest.currency}
                    </p>
                  </button>

                  <div className="flex items-center gap-2">
                    <StatusBadge
                      label={verified ? "Verified" : dest.verification_status}
                      variant={verified ? "success" : "warning"}
                    />
                    {!verified && (
                      <button
                        type="button"
                        disabled={busy}
                        onClick={() => onVerify(dest.id)}
                        className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
                      >
                        <CheckCircle2 className="h-3 w-3" />
                        Verify Sandbox
                      </button>
                    )}
                    <button
                      type="button"
                      disabled={busy}
                      onClick={() => onDelete(dest.id)}
                      aria-label={`Remove ${dest.masked_destination}`}
                      className="rounded-lg border border-borderSubtle p-1 text-textSecondary hover:text-rose-400 disabled:opacity-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
                {!verified && (
                  <p className="mt-2 flex items-center gap-1 text-[11px] text-amber-300">
                    <ShieldAlert className="h-3 w-3" />
                    Verification required before requesting a payout to this destination.
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
