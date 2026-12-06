import { ArrowLeft } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { StatementExport } from "../../components/wallet/StatementExport";
import { TransactionDetailsModal } from "../../components/wallet/TransactionDetailsModal";
import { TransactionFilters } from "../../components/wallet/TransactionFilters";
import { TransactionTable } from "../../components/wallet/TransactionTable";
import { ROUTES } from "../../constants/routes";
import { useWallet } from "../../hooks/useWallet";
import { useWalletTransactions } from "../../hooks/useWalletTransactions";
import type { WalletFilterScope, WalletTransaction } from "../../types/wallet";

export function WalletTransactionsPage() {
  const [page, setPage] = useState(1);
  const [scope, setScope] = useState<WalletFilterScope>("ALL");
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [selectedTx, setSelectedTx] = useState<WalletTransaction | null>(null);

  const { summaryQuery } = useWallet();
  const transactionsQuery = useWalletTransactions({
    page,
    page_size: 20,
    scope,
    status: status || undefined,
    search: search || undefined,
    date_from: dateFrom ? new Date(dateFrom).toISOString() : undefined,
    date_to: dateTo ? new Date(dateTo).toISOString() : undefined,
  });

  const currency = summaryQuery.data?.wallet.currency ?? "USD";

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <Link
            to={ROUTES.WALLET_DASHBOARD}
            className="inline-flex items-center gap-1.5 text-xs font-semibold text-champagne hover:text-gold"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Wallet Dashboard
          </Link>
          <h1 className="mt-2 text-2xl font-bold tracking-tight text-white">
            DEMO Transaction History
          </h1>
          <p className="mt-1 text-xs text-zinc-400">
            Immutable virtual ledger entries with backend pagination and audit details.
          </p>
        </div>
      </div>

      <StatementExport accountId={summaryQuery.data?.wallet.account_id} />

      <TransactionFilters
        scope={scope}
        status={status}
        search={search}
        dateFrom={dateFrom}
        dateTo={dateTo}
        onScopeChange={(val) => {
          setScope(val);
          setPage(1);
        }}
        onStatusChange={(val) => {
          setStatus(val);
          setPage(1);
        }}
        onSearchChange={(val) => {
          setSearch(val);
          setPage(1);
        }}
        onDateFromChange={(val) => {
          setDateFrom(val);
          setPage(1);
        }}
        onDateToChange={(val) => {
          setDateTo(val);
          setPage(1);
        }}
      />

      <TransactionTable
        data={transactionsQuery.data}
        currency={currency}
        isLoading={transactionsQuery.isLoading}
        page={page}
        onPageChange={setPage}
        onSelectTransaction={setSelectedTx}
      />

      <TransactionDetailsModal
        transaction={selectedTx}
        currency={currency}
        onClose={() => setSelectedTx(null)}
      />
    </div>
  );
}
