import { AlertTriangle, Bell, Check, CheckCircle2, ShieldAlert, Trash2 } from "lucide-react";
import { Link } from "react-router-dom";
import { Card } from "../../../components/common/Card";
import { EmptyState } from "../../../components/common/EmptyState";
import { StatusBadge } from "../../../components/common/StatusBadge";
import { TransactionCard } from "../../../components/common/TransactionCard";
import { ROUTES } from "../../../constants/routes";
import type {
  DashboardAlert,
  DashboardTransactionItem,
} from "../../../services/dashboardService";
import type { BackendNotification } from "../../../services/notificationService";

interface DashboardWalletAndAlertsProps {
  alerts: DashboardAlert[];
  transactions: DashboardTransactionItem[];
  notifications: BackendNotification[];
  unreadCount: number;
  onMarkRead: (id: number) => void;
  onDeleteNotification: (id: number) => void;
}

export function DashboardWalletAndAlerts({
  alerts,
  transactions,
  notifications,
  unreadCount,
  onMarkRead,
  onDeleteNotification,
}: DashboardWalletAndAlertsProps) {
  return (
    <div className="grid gap-6 lg:grid-cols-12">
      {/* Recent Wallet Transactions */}
      <div className="lg:col-span-6">
        <Card
          title="Wallet & Recent Transactions"
          subtitle="Immutable Demo ledger activity"
          actions={
            <Link
              to={ROUTES.TRANSACTIONS}
              className="text-xs font-semibold text-champagne hover:text-gold"
            >
              All Transactions →
            </Link>
          }
        >
          {transactions.length === 0 ? (
            <EmptyState
              title="No transactions yet"
              description="Demo account funding, trade reservations, and profit/loss settlements appear here."
            />
          ) : (
            <div className="space-y-2.5">
              {transactions.map((tx) => (
                <TransactionCard
                  key={tx.id}
                  reference={tx.transaction_reference}
                  typeLabel={tx.transaction_type.replace(/_/g, " ")}
                  amount={Number(tx.amount).toFixed(2)}
                  currency={tx.currency}
                  status={tx.status}
                  timestamp={tx.created_at}
                  description={tx.description}
                />
              ))}
            </div>
          )}
        </Card>
      </div>

      {/* Verification & Account Alerts + Notifications Preview */}
      <div className="space-y-6 lg:col-span-6">
        <Card
          title="Verification & Account Alerts"
          subtitle="Live status checks from backend authentication and KYC records"
        >
          {alerts.length === 0 ? (
            <div className="flex items-center gap-2.5 text-xs text-[#20C997]">
              <CheckCircle2 className="h-4 w-4" />
              <span>All account verification checks are complete.</span>
            </div>
          ) : (
            <div className="space-y-2.5">
              {alerts.map((alert) => {
                const borderClass =
                  alert.severity === "danger"
                    ? "border-[#F05D5E]/40 bg-[#F05D5E]/10"
                    : alert.severity === "warning"
                    ? "border-amber-500/35 bg-amber-500/10"
                    : alert.severity === "success"
                    ? "border-[#20C997]/35 bg-[#20C997]/10"
                    : "border-borderSubtle bg-obsidianPanel";

                return (
                  <div
                    key={alert.code}
                    className={`flex flex-wrap items-center justify-between gap-3 rounded-xl border p-3 text-xs ${borderClass}`}
                  >
                    <div className="flex items-start gap-2.5">
                      {alert.severity === "success" ? (
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-[#20C997]" />
                      ) : alert.severity === "danger" ? (
                        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-[#F05D5E]" />
                      ) : (
                        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
                      )}
                      <div>
                        <p className="font-semibold text-white">{alert.title}</p>
                        <p className="mt-0.5 text-[11px] text-zinc-300">
                          {alert.message}
                        </p>
                      </div>
                    </div>
                    <Link
                      to={alert.action_route}
                      className="rounded-lg border border-gold/40 bg-obsidian px-2.5 py-1 text-[11px] font-semibold text-champagne hover:bg-gold/15"
                    >
                      {alert.action_label}
                    </Link>
                  </div>
                );
              })}
            </div>
          )}
        </Card>

        <Card
          title="Notifications Preview"
          actions={
            <div className="flex items-center gap-2">
              {unreadCount > 0 && (
                <StatusBadge label={`${unreadCount} UNREAD`} variant="gold" />
              )}
              <Link
                to={ROUTES.NOTIFICATIONS}
                className="text-xs font-semibold text-champagne hover:text-gold"
              >
                View All →
              </Link>
            </div>
          }
        >
          {notifications.length === 0 ? (
            <EmptyState
              icon={<Bell className="h-5 w-5" />}
              title="No notifications"
              description="Verification updates, trade alerts, and security notices appear here."
            />
          ) : (
            <div className="space-y-2">
              {notifications.map((n) => (
                <div
                  key={n.id}
                  className={`flex items-start justify-between gap-3 rounded-xl border p-3 text-xs ${
                    n.is_read
                      ? "border-borderSubtle bg-obsidianPanel"
                      : "border-gold/35 bg-gold/5"
                  }`}
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-white">{n.title}</span>
                      <StatusBadge label={n.category} variant="neutral" />
                    </div>
                    <p className="mt-0.5 text-[11px] text-textSecondary">
                      {n.message}
                    </p>
                  </div>
                  <div className="flex shrink-0 items-center gap-1">
                    {!n.is_read && (
                      <button
                        type="button"
                        aria-label={`Mark ${n.title} read`}
                        onClick={() => onMarkRead(n.id)}
                        className="rounded border border-borderSubtle p-1 text-[#20C997] hover:bg-[#20C997]/10"
                      >
                        <Check className="h-3 w-3" />
                      </button>
                    )}
                    <button
                      type="button"
                      aria-label={`Clear ${n.title}`}
                      onClick={() => onDeleteNotification(n.id)}
                      className="rounded border border-borderSubtle p-1 text-textSecondary hover:text-[#F05D5E]"
                    >
                      <Trash2 className="h-3 w-3" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
