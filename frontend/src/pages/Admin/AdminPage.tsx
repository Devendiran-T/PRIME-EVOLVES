import { useQuery } from "@tanstack/react-query";
import { Activity, AlertTriangle, ShieldCheck } from "lucide-react";
import { ErrorState } from "../../components/common/ErrorState";
import { PageHeader } from "../../components/common/PageHeader";
import { StatusBadge } from "../../components/common/StatusBadge";
import { MarketCatalogPreview } from "../../features/markets/MarketCatalogPreview";
import { adminService } from "../../services/adminService";
import { extractApiErrorMessage } from "../../services/apiClient";

export function AdminPage() {
  const overviewQuery = useQuery({
    queryKey: ["admin-overview"],
    queryFn: () => adminService.getOverview(),
    retry: false,
  });

  const opsQuery = useQuery({
    queryKey: ["admin-dashboard-overview"],
    queryFn: () => adminService.getDashboardOverview(),
    retry: false,
  });

  const healthQuery = useQuery({
    queryKey: ["admin-dashboard-health"],
    queryFn: () => adminService.getIntegrationHealth(),
    retry: false,
  });

  const latencyQuery = useQuery({
    queryKey: ["admin-trading-latency"],
    queryFn: () => adminService.getTradingLatency(15),
    retry: false,
    refetchInterval: 15000,
  });

  const ops = opsQuery.data;

  const kpiCards = ops
    ? [
        { label: "Total Registered Users", value: ops.total_registered_users },
        { label: "Active Users", value: ops.active_users },
        { label: "Suspended Users", value: ops.suspended_users },
        { label: "Pending KYC Reviews", value: ops.pending_kyc_reviews },
        { label: "Approved KYC Accounts", value: ops.approved_kyc_accounts },
        { label: "Total Demo Trades", value: ops.total_demo_trades },
        { label: "Open Trades", value: ops.open_trades },
        { label: "Settled Trades", value: ops.settled_trades },
        { label: "Pending Deposits", value: ops.pending_deposits },
        { label: "Confirmed Deposits", value: ops.confirmed_deposits },
        { label: "Pending Withdrawals", value: ops.pending_withdrawals },
        { label: "Completed Withdrawals", value: ops.completed_withdrawals },
        { label: "Demo Wallet Balances", value: `$${ops.total_demo_wallet_balances}` },
        { label: "Open Support Tickets", value: ops.open_support_tickets },
      ]
    : [
        { label: "Total Users", value: overviewQuery.data?.total_users ?? "—" },
        { label: "Active Accounts", value: overviewQuery.data?.active_accounts ?? "—" },
        { label: "Total Assets", value: overviewQuery.data?.total_assets ?? "—" },
        { label: "Tradable Assets", value: overviewQuery.data?.tradable_assets ?? "—" },
        {
          label: "Real Trading Mode",
          value: overviewQuery.data?.real_trading_enabled ? "ENABLED" : "DEMO / SANDBOX ONLY",
        },
      ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Admin & Operations Overview"
        subtitle="Centralized KPI telemetry, safety gates, and provider integration health."
        badge={<StatusBadge label="ADMIN OPERATIONS" variant="gold" />}
      />

      {overviewQuery.isError && opsQuery.isError && (
        <ErrorState
          title="Unable to load admin overview"
          message={extractApiErrorMessage(overviewQuery.error)}
          onRetry={() => {
            overviewQuery.refetch();
            opsQuery.refetch();
          }}
        />
      )}

      {ops && (
        <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-200 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-amber-400" />
            <span className="font-semibold">Production Real-Money Safety Gates Locked:</span>
            <span>
              Real Trading={String(ops.real_trading_enabled)} · Prod Deposits=
              {String(ops.production_deposits_enabled)} · Prod Withdrawals=
              {String(ops.production_withdrawals_enabled)} · Prod Promotions=
              {String(ops.production_promotions_enabled)}
            </span>
          </div>
          <StatusBadge label="SANDBOX / DEMO MODE" variant="gold" />
        </div>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4 xl:grid-cols-5">
        {kpiCards.map((card) => (
          <div key={card.label} className="rounded-xl border border-border bg-panel p-4">
            <p className="text-[11px] font-semibold uppercase tracking-wider text-textSecondary">
              {card.label}
            </p>
            <p className="mt-2 font-mono text-xl font-bold text-white">{card.value}</p>
          </div>
        ))}
      </div>

      {healthQuery.data && healthQuery.data.length > 0 && (
        <div className="rounded-xl border border-border bg-panel p-5">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-emerald-400" />
              <h2 className="text-sm font-semibold text-white">Integration & Provider Health</h2>
            </div>
            <StatusBadge label={`${healthQuery.data.length} SERVICES`} variant="neutral" />
          </div>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
            {healthQuery.data.map((item) => (
              <div
                key={item.service_name}
                className="flex items-start justify-between gap-3 rounded-lg border border-border/70 bg-background/60 p-3"
              >
                <div>
                  <p className="text-xs font-semibold text-white">{item.service_name}</p>
                  <p className="mt-0.5 text-[11px] text-textSecondary">{item.details}</p>
                  <p className="mt-1 font-mono text-[10px] text-zinc-500">{item.environment}</p>
                </div>
                <StatusBadge
                  label={item.status}
                  variant={
                    item.status === "CONNECTED" || item.status === "ONLINE"
                      ? "success"
                      : item.status === "LOCKED"
                        ? "gold"
                        : "warning"
                  }
                />
              </div>
            ))}
          </div>
        </div>
      )}

      {healthQuery.isError && (
        <div className="flex items-center gap-2 rounded-lg border border-border bg-panel p-3 text-xs text-textSecondary">
          <AlertTriangle className="h-4 w-4 text-amber-400" />
          <span>Integration health telemetry requires provider read permissions.</span>
        </div>
      )}

      <MarketCatalogPreview />

      {latencyQuery.data && (
        <div className="rounded-xl border border-gold/25 bg-panel p-4">
          <div className="mb-3 flex items-center justify-between">
            <div className="flex items-center gap-2">
              <Activity className="h-4 w-4 text-champagne" />
              <h2 className="text-sm font-semibold text-white">
                Trade Entry Latency Telemetry
              </h2>
            </div>
            <StatusBadge
              label={`${latencyQuery.data.sample_count} TRACES`}
              variant="gold"
            />
          </div>
          <div className="grid grid-cols-2 gap-2.5 sm:grid-cols-6">
            {[
              { label: "Avg Total", val: `${latencyQuery.data.avg_total_ms.toFixed(1)} ms` },
              { label: "P50 Total", val: `${latencyQuery.data.p50_total_ms.toFixed(1)} ms` },
              { label: "P95 Total", val: `${latencyQuery.data.p95_total_ms.toFixed(1)} ms` },
              { label: "Validation", val: `${latencyQuery.data.avg_validation_ms.toFixed(1)} ms` },
              { label: "Provider", val: `${latencyQuery.data.avg_provider_ms.toFixed(1)} ms` },
              { label: "DB + Ack", val: `${(latencyQuery.data.avg_db_ms + latencyQuery.data.avg_ack_ms).toFixed(1)} ms` },
            ].map((m) => (
              <div
                key={m.label}
                className="rounded-lg border border-border/70 bg-background/60 p-2.5"
              >
                <p className="text-[10px] text-textSecondary">{m.label}</p>
                <p className="mt-1 font-mono text-xs font-bold text-champagne">
                  {m.val}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
