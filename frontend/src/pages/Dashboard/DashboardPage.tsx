import { useQuery, useQueryClient } from "@tanstack/react-query";
import { motion, useReducedMotion } from "framer-motion";
import { useState } from "react";
import { Card } from "../../components/common/Card";
import { ErrorState } from "../../components/common/ErrorState";
import { LoadingSkeleton } from "../../components/common/LoadingSkeleton";
import { DashboardAnalyticsPanel } from "../../features/dashboard/components/DashboardAnalyticsPanel";
import { DashboardBalanceSection } from "../../features/dashboard/components/DashboardBalanceSection";
import { DashboardMarketOverview } from "../../features/dashboard/components/DashboardMarketOverview";
import { DashboardQuickActions } from "../../features/dashboard/components/DashboardQuickActions";
import { DashboardTradingOverview } from "../../features/dashboard/components/DashboardTradingOverview";
import { DashboardWalletAndAlerts } from "../../features/dashboard/components/DashboardWalletAndAlerts";
import { DashboardWatchlistPreview } from "../../features/dashboard/components/DashboardWatchlistPreview";
import { DashboardWelcome } from "../../features/dashboard/components/DashboardWelcome";
import { accountService } from "../../services/accountService";
import { extractApiErrorMessage } from "../../services/apiClient";
import {
  dashboardService,
  type AnalyticsPeriod,
  type DashboardBalance,
} from "../../services/dashboardService";
import { marketService } from "../../services/marketService";
import { useAuthStore } from "../../stores/useAuthStore";
import { useToastStore } from "../../stores/useToastStore";

export function DashboardPage() {
  const prefersReducedMotion = useReducedMotion();
  const queryClient = useQueryClient();
  const pushToast = useToastStore((s) => s.pushToast);
  const { user, activeAccount, setActiveAccount } = useAuthStore();
  const [period, setPeriod] = useState<AnalyticsPeriod>("30d");
  const [creatingDemo, setCreatingDemo] = useState(false);
  const [accountError, setAccountError] = useState<string | null>(null);

  const overviewQuery = useQuery({
    queryKey: ["dashboard-overview", period],
    queryFn: () => dashboardService.getOverview(period),
    retry: false,
  });

  const overview = overviewQuery.data;
  const effectiveUser = overview?.user ?? user;
  const firstName =
    overview?.first_name ??
    (user?.full_name?.trim().split(" ")[0] || "Trader");

  const fallbackBalance: DashboardBalance | null = activeAccount
    ? {
        account_id: activeAccount.id,
        account_number: activeAccount.account_number,
        account_type: activeAccount.account_type,
        currency: activeAccount.currency,
        total_balance: activeAccount.balance,
        available_balance: activeAccount.balance,
        reserved_balance: "0.00",
        is_virtual_funds: activeAccount.account_type === "DEMO",
        real_trading_enabled: activeAccount.real_trading_enabled,
      }
    : null;

  const balance = overview?.balance ?? fallbackBalance;
  const watchlist = overview?.watchlist ?? [];
  const favoriteIds = watchlist.map((w) => w.id);

  const invalidateDashboard = () => {
    queryClient.invalidateQueries({ queryKey: ["dashboard-overview"] });
  };

  const handleCreateDemo = async () => {
    setAccountError(null);
    setCreatingDemo(true);
    try {
      const created = await accountService.createDemoAccount("USD");
      setActiveAccount(created);
      invalidateDashboard();
      pushToast({
        title: "Demo Account Created",
        message: `${created.account_number} initialized with $10,000 virtual funds.`,
        tone: "success",
      });
    } catch (err) {
      setAccountError(extractApiErrorMessage(err));
    } finally {
      setCreatingDemo(false);
    }
  };

  const handleToggleFavorite = async (assetId: number) => {
    try {
      if (favoriteIds.includes(assetId)) {
        await marketService.removeFavorite(assetId);
      } else {
        await marketService.addFavorite(assetId);
      }
      invalidateDashboard();
    } catch (err) {
      pushToast({
        title: "Watchlist update failed",
        message: extractApiErrorMessage(err),
        tone: "error",
      });
    }
  };

  const handleMoveFavorite = async (index: number, direction: -1 | 1) => {
    const targetIndex = index + direction;
    if (targetIndex < 0 || targetIndex >= watchlist.length) return;
    const reordered = [...watchlist];
    const [moved] = reordered.splice(index, 1);
    reordered.splice(targetIndex, 0, moved);
    try {
      await dashboardService.reorderWatchlist(reordered.map((a) => a.id));
      invalidateDashboard();
    } catch (err) {
      pushToast({
        title: "Reorder failed",
        message: extractApiErrorMessage(err),
        tone: "error",
      });
    }
  };

  const handleMarkNotificationRead = async (id: number) => {
    try {
      await dashboardService.markNotificationRead(id);
      invalidateDashboard();
    } catch {
      // ignore transient error
    }
  };

  const handleDeleteNotification = async (id: number) => {
    try {
      await dashboardService.deleteNotification(id);
      invalidateDashboard();
    } catch {
      // ignore transient error
    }
  };

  return (
    <div className="space-y-6">
      <DashboardWelcome
        user={effectiveUser}
        firstName={firstName}
        accountNumber={balance?.account_number ?? null}
        unreadNotifications={overview?.notifications.unread_count ?? 0}
      />

      {overviewQuery.isError && (
        <ErrorState
          title="Unable to refresh dashboard overview"
          message={extractApiErrorMessage(overviewQuery.error)}
          onRetry={() => overviewQuery.refetch()}
        />
      )}

      {overviewQuery.isLoading && !balance ? (
        <div className="grid gap-6 lg:grid-cols-12">
          <Card className="lg:col-span-6">
            <LoadingSkeleton lines={4} />
          </Card>
          <Card className="lg:col-span-6">
            <LoadingSkeleton lines={4} />
          </Card>
        </div>
      ) : (
        <motion.div
          initial={prefersReducedMotion ? false : { opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.2 }}
          className="space-y-6"
        >
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="lg:col-span-7">
              <DashboardBalanceSection
                balance={balance}
                creatingDemo={creatingDemo}
                accountError={accountError}
                onCreateDemo={handleCreateDemo}
              />
            </div>
            <div className="lg:col-span-5">
              <DashboardWatchlistPreview
                items={watchlist}
                onMove={handleMoveFavorite}
                onRemove={handleToggleFavorite}
              />
            </div>
          </div>

          <DashboardQuickActions />

          <DashboardMarketOverview
            categories={overview?.market_overview.categories ?? []}
            items={overview?.market_overview.items ?? []}
            favoriteIds={favoriteIds}
            onToggleFavorite={handleToggleFavorite}
          />

          <div className="grid gap-6 xl:grid-cols-12">
            <div className="xl:col-span-7">
              <DashboardTradingOverview
                analytics={overview?.analytics ?? null}
                recentTrades={overview?.recent_trades ?? []}
              />
            </div>
            <div className="xl:col-span-5">
              <DashboardAnalyticsPanel
                period={period}
                analytics={overview?.analytics ?? null}
                onPeriodChange={setPeriod}
              />
            </div>
          </div>

          <DashboardWalletAndAlerts
            alerts={overview?.verification_alerts ?? []}
            transactions={overview?.recent_transactions ?? []}
            notifications={overview?.notifications.items ?? []}
            unreadCount={overview?.notifications.unread_count ?? 0}
            onMarkRead={handleMarkNotificationRead}
            onDeleteNotification={handleDeleteNotification}
          />
        </motion.div>
      )}
    </div>
  );
}
