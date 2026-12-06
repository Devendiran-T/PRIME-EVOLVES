import { Download, FileSpreadsheet, FileText } from "lucide-react";
import { useState } from "react";
import { walletService } from "../../services/walletService";
import type { StatementFormat } from "../../types/wallet";

interface StatementExportProps {
  accountId?: number;
}

export function StatementExport({ accountId }: StatementExportProps) {
  const [exporting, setExporting] = useState<StatementFormat | null>(null);
  const [error, setError] = useState<string | null>(null);

  const handleExport = async (format: StatementFormat) => {
    setError(null);
    setExporting(format);
    try {
      const blob = await walletService.exportStatement({
        format,
        account_id: accountId,
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      const ext = format.toLowerCase();
      link.href = url;
      link.download = `prime_evolves_demo_statement.${ext}`;
      document.body.appendChild(link);
      link.click();
      link.remove();
      URL.revokeObjectURL(url);
    } catch {
      setError(`Unable to export ${format} statement right now.`);
    } finally {
      setExporting(null);
    }
  };

  return (
    <div className="rounded-2xl border border-gold/20 bg-[#151515] p-5">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <Download className="h-4 w-4 text-gold" />
            <h3 className="text-sm font-bold text-white">
              Demo Account Statement
            </h3>
          </div>
          <p className="mt-1 text-xs text-zinc-400">
            Export verified ledger statements marked{" "}
            <span className="font-semibold text-champagne">
              VIRTUAL DEMO ACCOUNT — NOT REAL MONEY
            </span>
          </p>
        </div>

        <div className="flex flex-col gap-2 sm:flex-row">
          <button
            type="button"
            disabled={exporting !== null}
            onClick={() => handleExport("PDF")}
            className="pe-gold-button inline-flex w-full items-center justify-center gap-2 rounded-full px-5 py-2 text-xs font-bold disabled:opacity-60 sm:w-auto"
          >
            <FileText className="h-3.5 w-3.5" />
            {exporting === "PDF" ? "Generating PDF..." : "Download PDF"}
          </button>
          <button
            type="button"
            disabled={exporting !== null}
            onClick={() => handleExport("CSV")}
            className="inline-flex w-full items-center justify-center gap-2 rounded-full border border-gold/35 bg-white/[0.03] px-5 py-2 text-xs font-semibold text-champagne transition hover:bg-gold/10 disabled:opacity-60 sm:w-auto"
          >
            <FileSpreadsheet className="h-3.5 w-3.5" />
            {exporting === "CSV" ? "Generating CSV..." : "Download CSV"}
          </button>
        </div>
      </div>

      {error && (
        <p className="mt-3 text-xs text-[#F05D5E]" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}
