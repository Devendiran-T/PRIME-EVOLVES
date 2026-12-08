import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, Lock, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { walletService } from "../../services/walletService";
import { BalanceHistoryChart } from "../../components/wallet/BalanceHistoryChart";
import { DemoResetDialog } from "../../components/wallet/DemoResetDialog";
import { StatementExport } from "../../components/wallet/StatementExport";
import { TransactionDetailsModal } from "../../components/wallet/TransactionDetailsModal";
import { TransactionFilters } from "../../components/wallet/TransactionFilters";
import { TransactionTable } from "../../components/wallet/TransactionTable";
import { WalletBalanceCard } from "../../components/wallet/WalletBalanceCard";
import { WalletSummaryCards } from "../../components/wallet/WalletSummaryCards";
import { ROUTES } from "../../constants/routes";
import { useWallet, useWalletAnalytics } from "../../hooks/useWallet";
import { useWalletTransactions } from "../../hooks/useWalletTransactions";
import type {
  AnalyticsRange,
  WalletFilterScope,
  WalletTransaction,
} from "../../types/wallet";

export function WalletPage() {
  const [walletMode, setWalletMode] = useState<"DEMO" | "LIVE">("DEMO");
  const [range, setRange] = useState<AnalyticsRange>("30d");
  const [page, setPage] = useState(1);
  const [scope, setScope] = useState<WalletFilterScope>("ALL");
  const [status, setStatus] = useState("");
  const [search, setSearch] = useState("");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [resetOpen, setResetOpen] = useState(false);
  const [selectedTx, setSelectedTx] = useState<WalletTransaction | null>(null);

  const { summaryQuery, resetMutation, refresh } = useWallet();
  const analyticsQuery = useWalletAnalytics(range);
  const transactionsQuery = useWalletTransactions({
    page,
    page_size: 10,
    scope,
    status: status || undefined,
    search: search || undefined,
    date_from: dateFrom ? new Date(dateFrom).toISOString() : undefined,
    date_to: dateTo ? new Date(dateTo).toISOString() : undefined,
  });

  const summary = summaryQuery.data;

  const reconciliationQuery = useQuery({
    queryKey: ["wallet-reconciliation", summary?.wallet.id],
    queryFn: () => walletService.getWalletReconciliation(summary!.wallet.id),
    enabled: Boolean(summary?.wallet.id),
    retry: false,
  });

  const handleResetConfirm = (reason: string) => {
    resetMutation.mutate(reason, {
      onSuccess: () => {
        setResetOpen(false);
      },
    });
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-2xl font-bold tracking-tight text-white">
              PRIME EVOLVES Wallet
            </h1>
            <span className="rounded-full border border-gold/40 bg-gold/15 px-3 py-0.5 text-[11px] font-bold tracking-wider text-champagne">
              DEMO FUNDS — VIRTUAL BALANCE
            </span>
          </div>
          <p className="mt-1 text-xs text-zinc-400">
            Virtual balance, trade reservations, immutable ledger, and statement exports.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <span className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-[#151515] px-3 py-1.5 text-[11px] font-medium text-zinc-400">
            <ShieldCheck className="h-3.5 w-3.5 text-gold" />
            Real-Money Funding Disabled
          </span>
          <Link
            to={ROUTES.DEPOSIT}
            className="inline-flex items-center gap-1.5 rounded-full border border-borderSubtle bg-obsidianPanel px-3.5 py-1.5 text-xs font-medium text-white transition hover:border-gold/40"
          >
            Deposit
          </Link>
          <Link
            to={ROUTES.WITHDRAW}
            className="inline-flex items-center gap-1.5 rounded-full border border-borderSubtle bg-obsidianPanel px-3.5 py-1.5 text-xs font-medium text-white transition hover:border-gold/40"
          >
            Withdraw
          </Link>
          <Link
            to={ROUTES.TERMINAL}
            className="inline-flex items-center gap-1.5 rounded-full border border-gold/35 bg-gold/10 px-4 py-1.5 text-xs font-semibold text-champagne transition hover:bg-gold/20"
          >
            Open Trading Terminal
            <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        </div>
      </div>

      {/* Account Type Selector: DEMO WALLET vs LIVE WALLET (Inactive) */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-borderSubtle bg-[#101010] p-2">
        <div className="inline-flex rounded-xl bg-[#070707] p-1 text-xs">
          <button
            type="button"
            onClick={() => setWalletMode("DEMO")}
            aria-pressed={walletMode === "DEMO"}
            className={`rounded-lg px-4 py-1.5 font-semibold transition ${
              walletMode === "DEMO"
                ? "border border-gold/40 bg-gold/20 text-champagne"
                : "text-zinc-400 hover:text-white"
            }`}
          >
            DEMO WALLET
          </button>
          <button
            type="button"
            onClick={() => setWalletMode("LIVE")}
            aria-pressed={walletMode === "LIVE"}
            className={`inline-flex items-center gap-1.5 rounded-lg px-4 py-1.5 font-semibold transition ${
              walletMode === "LIVE"
                ? "border border-rose-500/40 bg-rose-500/20 text-rose-300"
                : "text-zinc-400 hover:text-white"
            }`}
          >
            <Lock className="h-3.5 w-3.5" />
            <span>LIVE WALLET</span>
          </button>
        </div>
        <span className="px-2 font-mono text-[11px] text-zinc-400">
          Reconciliation:{" "}
          <strong className="text-[#20C997]">
            {reconciliationQuery.data?.status ??
              (summary?.reconciled ? "MATCHED" : "PENDING")}
          </strong>
        </span>
      </div>

      {walletMode === "LIVE" ? (
        <div className="rounded-2xl border border-rose-500/30 bg-[#151515] p-6">
          <div className="flex items-start gap-3">
            <Lock className="mt-0.5 h-5 w-5 text-rose-400" />
            <div className="space-y-1.5">
              <h2 className="text-base font-bold text-white">
                Live Wallet Inactive — Authorization Required
              </h2>
              <p className="text-xs leading-relaxed text-zinc-400">
                Real-money deposits, withdrawals, live trading funding, and demo-to-live transfers remain disabled until regulatory authorization, jurisdiction approval, and regulated payment provider integrations are configured.
              </p>
            </div>
          </div>
        </div>
      ) : (
        <>
      {/* Main Balance Card */}
      <WalletBalanceCard
        summary={summary}
        isLoading={summaryQuery.isLoading}
        isRefreshing={summaryQuery.isFetching}
        onRefresh={refresh}
        onOpenReset={() => setResetOpen(true)}
        transactionsHref={ROUTES.WALLET_TRANSACTIONS}
      />

      {/* Four Summary Cards */}
      <WalletSummaryCards
        summary={summary}
        isLoading={summaryQuery.isLoading}
      />

      {/* Analytics Chart + Statement Export */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="lg:col-span-8">
          <BalanceHistoryChart
            analytics={analyticsQuery.data}
            range={range}
            isLoading={analyticsQuery.isLoading}
            onRangeChange={setRange}
          />
        </div>
        <div className="space-y-4 lg:col-span-4">
          <StatementExport accountId={summary?.wallet.account_id} />

          <div className="rounded-2xl border border-gold/20 bg-[#151515] p-5">
            <h3 className="text-sm font-bold text-white">Ledger Summary</h3>
            <dl className="mt-3 space-y-2.5 text-xs">
              <div className="flex items-center justify-between">
                <dt className="text-zinc-400">Total Virtual Credits</dt>
                <dd className="font-mono font-semibold text-[#20C997]">
                  +${Number(analyticsQuery.data?.total_credits ?? 0).toFixed(2)}
                </dd>
              </div>
              <div className="flex items-center justify-between">
                <dt className="text-zinc-400">Reserved Trade Volume</dt>
                <dd className="font-mono font-semibold text-white">
                  ${Number(analyticsQuery.data?.total_reserved_volume ?? 0).toFixed(2)}
                </dd>
              </div>
              <div className="flex items-center justify-between">
                <dt className="text-zinc-400">Demo Reset Count</dt>
                <dd className="font-mono font-semibold text-champagne">
                  {summary?.reset_count ?? 0}
                </dd>
              </div>
            </dl>
          </div>
        </div>
      </div>

      {/* Transaction Filters & Ledger Table */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-white">
            Recent Ledger Activity
          </h2>
          <Link
            to={ROUTES.WALLET_TRANSACTIONS}
            className="text-xs font-semibold text-champagne hover:text-gold"
          >
            View Full Transaction History →
          </Link>
        </div>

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
          currency={summary?.wallet.currency ?? "USD"}
          isLoading={transactionsQuery.isLoading}
          page={page}
          onPageChange={setPage}
          onSelectTransaction={setSelectedTx}
        />
      </div>
        </>
      )}

      {/* Modals */}
      <DemoResetDialog
        open={resetOpen}
        canReset={summary?.can_reset ?? false}
        blockReason={summary?.reset_block_reason ?? null}
        initialBalance={summary?.wallet.initial_balance ?? "10000.00"}
        currency={summary?.wallet.currency ?? "USD"}
        isSubmitting={resetMutation.isPending}
        onClose={() => setResetOpen(false)}
        onConfirm={handleResetConfirm}
      />

      <TransactionDetailsModal
        transaction={selectedTx}
        currency={summary?.wallet.currency ?? "USD"}
        onClose={() => setSelectedTx(null)}
      />
    </div>
  );
}
