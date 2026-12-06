import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { Link } from "react-router-dom";
import { Card } from "../../components/common/Card";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { LoadingSpinner } from "../../components/common/LoadingSpinner";
import { StatusBadge } from "../../components/common/StatusBadge";
import { ROUTES } from "../../constants/routes";
import { MarketCatalogPreview } from "../../features/markets/MarketCatalogPreview";
import { useHealth } from "../../hooks/useHealth";
import { accountService } from "../../services/accountService";
import { extractApiErrorMessage } from "../../services/apiClient";
import { providerService } from "../../services/providerService";
import { useAuthStore } from "../../stores/useAuthStore";

export function DashboardPage() {
  const { user, activeAccount, setActiveAccount } = useAuthStore();
  const [creatingDemo, setCreatingDemo] = useState(false);
  const [accountError, setAccountError] = useState<string | null>(null);

  const healthQuery = useHealth();
  const providersQuery = useQuery({
    queryKey: ["provider-statuses"],
    queryFn: () => providerService.listStatuses(),
  });
  const accountsQuery = useQuery({
    queryKey: ["user-accounts"],
    queryFn: () => accountService.listAccounts(),
  });

  const handleCreateDemo = async () => {
    setAccountError(null);
    setCreatingDemo(true);
    try {
      const created = await accountService.createDemoAccount("USD");
      setActiveAccount(created);
      await accountsQuery.refetch();
    } catch (err) {
      setAccountError(extractApiErrorMessage(err));
    } finally {
      setCreatingDemo(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-white">
            Welcome{user?.full_name ? `, ${user.full_name}` : ""}
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Account overview, active demo balance, and platform health.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <Link
            to={ROUTES.TERMINAL}
            className="rounded-lg bg-accent px-3.5 py-2 text-xs font-semibold text-slate-950 hover:bg-accentHover"
          >
            Open Terminal
          </Link>
          <Link
            to={ROUTES.SETTINGS}
            className="rounded-lg border border-borderSubtle px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-elevated"
          >
            Account Settings
          </Link>
          <Link
            to={ROUTES.SECURITY}
            className="rounded-lg border border-borderSubtle px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-elevated"
          >
            Security
          </Link>
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <Card title="Active Trading Account">
          {accountError && <ErrorBanner message={accountError} />}
          {accountsQuery.isLoading && <LoadingSpinner />}
          {activeAccount ? (
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Account Number</span>
                <span className="font-mono text-slate-200">
                  {activeAccount.account_number}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Mode</span>
                <StatusBadge label={activeAccount.account_type} variant="warning" />
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Balance</span>
                <span className="font-mono text-base font-semibold text-white">
                  {Number(activeAccount.balance).toLocaleString(undefined, {
                    minimumFractionDigits: 2,
                    maximumFractionDigits: 2,
                  })}{" "}
                  {activeAccount.currency}
                </span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Status</span>
                <StatusBadge label={activeAccount.status} variant="success" />
              </div>
            </div>
          ) : (
            <div className="space-y-3 text-xs text-slate-400">
              <p>No active demo account initialized yet.</p>
              <button
                type="button"
                onClick={handleCreateDemo}
                disabled={creatingDemo}
                className="rounded-lg bg-accent px-3 py-1.5 font-semibold text-slate-950 hover:bg-accentHover disabled:opacity-60"
              >
                {creatingDemo ? "Creating..." : "Create Demo Account"}
              </button>
            </div>
          )}
        </Card>

        <Card title="Profile & Status">
          {user && (
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Email</span>
                <span className="truncate pl-2 text-slate-200">{user.email}</span>
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Verification</span>
                <StatusBadge
                  label={user.email_verified ? "VERIFIED" : "PENDING"}
                  variant={user.email_verified ? "success" : "warning"}
                />
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Account Status</span>
                <StatusBadge
                  label={user.status}
                  variant={user.status === "ACTIVE" ? "success" : "warning"}
                />
              </div>
            </div>
          )}
        </Card>

        <Card title="Backend & Providers">
          {healthQuery.isLoading && <LoadingSpinner />}
          {healthQuery.isError && (
            <ErrorBanner message={extractApiErrorMessage(healthQuery.error)} />
          )}
          {healthQuery.data && (
            <div className="space-y-2 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-slate-400">API Status</span>
                <StatusBadge
                  label={healthQuery.data.status.toUpperCase()}
                  variant={
                    healthQuery.data.status === "healthy" ? "success" : "warning"
                  }
                />
              </div>
              <div className="flex items-center justify-between">
                <span className="text-slate-400">Registered Feeds</span>
                <span className="font-mono text-slate-200">
                  {providersQuery.data?.length ?? 0}
                </span>
              </div>
            </div>
          )}
        </Card>
      </div>

      <MarketCatalogPreview />
    </div>
  );
}
