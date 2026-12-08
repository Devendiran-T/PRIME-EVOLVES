import { useState } from "react";
import { Download, X } from "lucide-react";
import { PrimaryButton } from "../common/PrimaryButton";

type ExportCategory =
  | "TRADES"
  | "DEPOSITS"
  | "WITHDRAWALS"
  | "WALLET_TRANSACTIONS"
  | "REWARDS"
  | "ACTIVITY";

interface ExportHistoryModalProps {
  open: boolean;
  busy: boolean;
  onClose: () => void;
  onExport: (category: ExportCategory, format: "CSV" | "PDF") => void;
}

export function ExportHistoryModal({
  open,
  busy,
  onClose,
  onExport,
}: ExportHistoryModalProps) {
  const [category, setCategory] = useState<ExportCategory>("TRADES");
  const [format, setFormat] = useState<"CSV" | "PDF">("CSV");

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-xs"
      role="dialog"
      aria-label="Export History"
    >
      <div className="w-full max-w-md rounded-2xl border border-gold/40 bg-[#0B0F17] p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-borderSubtle pb-3">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-gold">
              Server-Side Export
            </p>
            <h3 className="text-sm font-semibold text-white">
              Download History Report
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close export modal"
            className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-4 text-xs">
          <div>
            <label
              htmlFor="export-category"
              className="block font-medium text-textSecondary"
            >
              History Category
            </label>
            <select
              id="export-category"
              value={category}
              onChange={(e) => setCategory(e.target.value as ExportCategory)}
              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-white"
            >
              <option value="TRADES">Trade History</option>
              <option value="DEPOSITS">Deposit History</option>
              <option value="WITHDRAWALS">Withdrawal History</option>
              <option value="WALLET_TRANSACTIONS">Wallet Transactions</option>
              <option value="REWARDS">Rewards History</option>
              <option value="ACTIVITY">Combined Account Activity</option>
            </select>
          </div>

          <div>
            <label
              htmlFor="export-format"
              className="block font-medium text-textSecondary"
            >
              File Format
            </label>
            <select
              id="export-format"
              value={format}
              onChange={(e) => setFormat(e.target.value as "CSV" | "PDF")}
              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-white"
            >
              <option value="CSV">CSV Spreadsheet (.csv)</option>
              <option value="PDF">Branded PDF Report (.pdf)</option>
            </select>
          </div>
        </div>

        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-borderSubtle px-3.5 py-2 text-xs text-textSecondary hover:text-white"
          >
            Cancel
          </button>
          <PrimaryButton
            type="button"
            disabled={busy}
            icon={<Download className="h-3.5 w-3.5" />}
            onClick={() => onExport(category, format)}
          >
            {busy ? "Generating..." : `Download ${format}`}
          </PrimaryButton>
        </div>
      </div>
    </div>
  );
}
