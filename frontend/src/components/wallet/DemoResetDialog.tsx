import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { AlertTriangle, RotateCcw, X } from "lucide-react";
import { useState } from "react";

interface DemoResetDialogProps {
  open: boolean;
  canReset: boolean;
  blockReason: string | null;
  initialBalance: string;
  currency: string;
  isSubmitting: boolean;
  onClose: () => void;
  onConfirm: (reason: string) => void;
}

export function DemoResetDialog({
  open,
  canReset,
  blockReason,
  initialBalance,
  currency,
  isSubmitting,
  onClose,
  onConfirm,
}: DemoResetDialogProps) {
  const prefersReducedMotion = useReducedMotion();
  const [reason, setReason] = useState("User requested virtual demo balance reset");

  return (
    <AnimatePresence>
      {open && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
          role="dialog"
          aria-modal="true"
          aria-labelledby="demo-reset-title"
        >
          <motion.div
            initial={prefersReducedMotion ? false : { opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            exit={prefersReducedMotion ? undefined : { opacity: 0, scale: 0.96 }}
            className="w-full max-w-md rounded-2xl border border-gold/30 bg-[#151515] p-6 shadow-2xl"
          >
            <div className="flex items-start justify-between gap-4">
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl border border-gold/30 bg-gold/10 text-gold">
                  <RotateCcw className="h-5 w-5" />
                </span>
                <div>
                  <h2
                    id="demo-reset-title"
                    className="text-base font-bold text-white"
                  >
                    Reset Virtual Demo Balance
                  </h2>
                  <p className="text-xs text-zinc-400">
                    VIRTUAL DEMO ACCOUNT — NOT REAL MONEY
                  </p>
                </div>
              </div>
              <button
                type="button"
                onClick={onClose}
                className="rounded-lg p-1 text-zinc-400 hover:bg-white/5 hover:text-white"
                aria-label="Close dialog"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-4 space-y-3 text-sm text-zinc-300">
              <p>
                This action resets your virtual DEMO account balance to{" "}
                <span className="font-mono font-bold text-champagne">
                  {Number(initialBalance).toLocaleString(undefined, {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2,
                  })}{" "}
                  {currency}
                </span>
                . Your previous transaction history remains preserved in the ledger.
              </p>

              {!canReset && blockReason && (
                <div className="flex items-start gap-2 rounded-xl border border-[#F05D5E]/40 bg-[#F05D5E]/10 p-3 text-xs text-[#F05D5E]">
                  <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
                  <span>{blockReason}</span>
                </div>
              )}

              <div>
                <label
                  htmlFor="demo-reset-reason"
                  className="mb-1 block text-xs font-medium text-zinc-400"
                >
                  Reset Reason
                </label>
                <input
                  id="demo-reset-reason"
                  type="text"
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  disabled={!canReset || isSubmitting}
                  className="w-full rounded-xl border border-white/10 bg-[#0b0b0b] px-3 py-2 text-xs text-white focus:border-gold focus:outline-none"
                />
              </div>
            </div>

            <div className="mt-6 flex items-center justify-end gap-3">
              <button
                type="button"
                onClick={onClose}
                className="rounded-full border border-white/15 px-4 py-2 text-xs font-semibold text-zinc-300 hover:bg-white/5"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={!canReset || isSubmitting || reason.trim().length < 3}
                onClick={() => onConfirm(reason.trim())}
                className="pe-gold-button rounded-full px-5 py-2 text-xs font-bold disabled:cursor-not-allowed disabled:opacity-50"
              >
                {isSubmitting ? "Resetting..." : "Confirm Reset"}
              </button>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
}
