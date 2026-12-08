import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, CheckCheck, MailOpen, Search, Settings, Trash2, X } from "lucide-react";
import { useState } from "react";
import { Card } from "../../components/common/Card";
import { EmptyState } from "../../components/common/EmptyState";
import { PageHeader } from "../../components/common/PageHeader";
import { SecondaryButton } from "../../components/common/SecondaryButton";
import { StatusBadge } from "../../components/common/StatusBadge";
import { useTerminalStore } from "../../features/terminal/stores/useTerminalStore";
import {
  notificationService,
  type NotificationPreferenceItem,
} from "../../services/notificationService";

const CATEGORIES = [
  "",
  "TRADING",
  "DEPOSIT",
  "WITHDRAWAL",
  "PROMOTION",
  "SUPPORT",
  "KYC",
  "SECURITY",
];

export function NotificationsPage() {
  const queryClient = useQueryClient();
  const [filter, setFilter] = useState<"ALL" | "UNREAD">("ALL");
  const [categoryFilter, setCategoryFilter] = useState<string>("");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [prefsOpen, setPrefsOpen] = useState(false);
  const [prefsDraft, setPrefsDraft] = useState<NotificationPreferenceItem[]>([]);
  const [prefsMsg, setPrefsMsg] = useState<string | null>(null);

  const terminalNotifications = useTerminalStore((s) => s.notifications);
  const markAllTerminalRead = useTerminalStore((s) => s.markAllNotificationsRead);

  const backendQuery = useQuery({
    queryKey: ["backend-notifications", categoryFilter, searchQuery],
    queryFn: () =>
      notificationService.list({
        category: categoryFilter || undefined,
        search: searchQuery || undefined,
      }),
    retry: false,
  });

  const merged = [
    ...(backendQuery.data ?? []).map((n) => ({
      serverId: n.id,
      id: `srv-${n.id}`,
      title: n.title,
      message: n.message,
      read: n.is_read,
      timestamp: n.created_at,
      category: n.category,
    })),
    ...terminalNotifications
      .filter(() => !categoryFilter || categoryFilter === "TRADING")
      .map((n) => ({
        serverId: null as number | null,
        id: n.id,
        title: n.title,
        message: n.message,
        read: n.read,
        timestamp: n.timestamp,
        category: "TERMINAL",
      })),
  ];

  const visible = filter === "UNREAD" ? merged.filter((n) => !n.read) : merged;

  const refreshAll = () => {
    void queryClient.invalidateQueries({ queryKey: ["backend-notifications"] });
  };

  const handleMarkAllRead = async () => {
    markAllTerminalRead();
    try {
      await notificationService.markAllRead();
      refreshAll();
    } catch {
      // ignore if offline
    }
  };

  const handleToggleRead = async (serverId: number | null, currentlyRead: boolean) => {
    if (!serverId) return;
    try {
      if (currentlyRead) {
        await notificationService.markUnread(serverId);
      } else {
        await notificationService.markRead(serverId);
      }
      refreshAll();
    } catch {
      // ignore
    }
  };

  const handleDelete = async (serverId: number | null) => {
    if (!serverId) return;
    try {
      await notificationService.deleteNotification(serverId);
      refreshAll();
    } catch {
      // ignore
    }
  };

  const openPreferences = async () => {
    setPrefsOpen(true);
    setPrefsMsg(null);
    try {
      const list = await notificationService.getPreferences();
      setPrefsDraft(list);
    } catch {
      setPrefsDraft([]);
    }
  };

  const savePreferences = async () => {
    try {
      const updated = await notificationService.updatePreferences(prefsDraft);
      setPrefsDraft(updated);
      setPrefsMsg("Notification preferences saved.");
    } catch {
      setPrefsMsg("Essential security notifications cannot be disabled.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Notifications"
        subtitle="Real-time alerts, deposit & withdrawal status updates, support replies, and preferences (PRD 16)."
        actions={
          <div className="flex flex-wrap gap-2">
            <SecondaryButton
              onClick={handleMarkAllRead}
              disabled={merged.every((n) => n.read)}
              icon={<CheckCheck className="h-3.5 w-3.5 text-gold" />}
            >
              Mark all read
            </SecondaryButton>
            <button
              type="button"
              onClick={() => void openPreferences()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-borderSubtle bg-obsidianPanel px-3.5 py-2 text-xs font-medium text-white hover:border-gold/40"
            >
              <Settings className="h-3.5 w-3.5 text-gold" />
              Alert Preferences
            </button>
          </div>
        }
      />

      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-2">
          {(["ALL", "UNREAD"] as const).map((tab) => (
            <button
              key={tab}
              type="button"
              onClick={() => setFilter(tab)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-semibold transition ${
                filter === tab
                  ? "border-gold/45 bg-gold/15 text-champagne"
                  : "border-borderSubtle bg-obsidianPanel text-textSecondary hover:text-white"
              }`}
            >
              {tab === "ALL" ? `All (${merged.length})` : "Unread"}
            </button>
          ))}
          <select
            aria-label="Notification category filter"
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="rounded-lg border border-borderSubtle bg-obsidianPanel px-3 py-1.5 text-xs text-white"
          >
            {CATEGORIES.map((c) => (
              <option key={c || "ALL"} value={c}>
                {c || "All Categories"}
              </option>
            ))}
          </select>
        </div>

        <div className="relative w-full sm:w-64">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-3.5 w-3.5 text-textSecondary" />
          <input
            type="text"
            aria-label="Search notifications"
            placeholder="Search alerts..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="w-full rounded-lg border border-borderSubtle bg-obsidian py-1.5 pl-8 pr-3 text-xs text-white placeholder:text-textSecondary"
          />
        </div>
      </div>

      <Card>
        {visible.length === 0 ? (
          <EmptyState
            icon={<Bell className="h-5 w-5" />}
            title="No notifications"
            description="Platform events, deposit/withdrawal confirmations, and support replies will appear here."
          />
        ) : (
          <div className="divide-y divide-borderSubtle/60">
            {visible.map((item) => (
              <div
                key={item.id}
                className="flex flex-wrap items-start justify-between gap-3 py-3 text-xs"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <StatusBadge
                      label={item.category}
                      variant={item.read ? "neutral" : "gold"}
                    />
                    <span className="font-semibold text-white">{item.title}</span>
                    {!item.read && (
                      <span className="h-2 w-2 rounded-full bg-gold" />
                    )}
                  </div>
                  <p className="text-textSecondary">{item.message}</p>
                  <p className="text-[10px] text-textSecondary">
                    {new Date(item.timestamp).toLocaleString()}
                  </p>
                </div>

                {item.serverId !== null && (
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      onClick={() => void handleToggleRead(item.serverId, item.read)}
                      className="inline-flex items-center gap-1 rounded-lg border border-borderSubtle px-2.5 py-1 text-[11px] text-textSecondary hover:text-white"
                    >
                      <MailOpen className="h-3 w-3" />
                      {item.read ? "Mark Unread" : "Mark Read"}
                    </button>
                    <button
                      type="button"
                      onClick={() => void handleDelete(item.serverId)}
                      aria-label="Delete notification"
                      className="rounded-lg border border-borderSubtle p-1 text-textSecondary hover:text-rose-400"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </Card>

      {prefsOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-xs"
          role="dialog"
          aria-label="Notification Preferences"
        >
          <div className="w-full max-w-lg rounded-2xl border border-gold/40 bg-[#0B0F17] p-6 shadow-2xl">
            <div className="flex items-center justify-between border-b border-borderSubtle pb-3">
              <h3 className="text-sm font-semibold text-white">
                Notification Channel Preferences
              </h3>
              <button
                type="button"
                onClick={() => setPrefsOpen(false)}
                aria-label="Close preferences"
                className="rounded-lg border border-borderSubtle p-1 text-textSecondary hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            {prefsMsg && (
              <p className="mt-3 rounded-lg border border-gold/30 bg-gold/10 px-3 py-2 text-xs text-champagne">
                {prefsMsg}
              </p>
            )}

            <div className="mt-4 max-h-80 space-y-2 overflow-y-auto text-xs">
              {prefsDraft.map((p) => {
                const locked = p.category === "SECURITY";
                return (
                  <label
                    key={`${p.channel}-${p.category}`}
                    className="flex items-center justify-between rounded-lg border border-borderSubtle bg-obsidianPanel px-3 py-2"
                  >
                    <span>
                      <span className="mr-2 font-mono text-[10px] text-gold">
                        {p.channel}
                      </span>
                      <span className="text-white">{p.category}</span>
                    </span>
                    <input
                      type="checkbox"
                      disabled={locked}
                      checked={p.is_enabled}
                      onChange={(e) =>
                        setPrefsDraft((prev) =>
                          prev.map((item) =>
                            item.channel === p.channel && item.category === p.category
                              ? { ...item, is_enabled: e.target.checked }
                              : item
                          )
                        )
                      }
                    />
                  </label>
                );
              })}
            </div>

            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={() => setPrefsOpen(false)}
                className="rounded-lg border border-borderSubtle px-3 py-1.5 text-xs text-textSecondary"
              >
                Close
              </button>
              <button
                type="button"
                onClick={() => void savePreferences()}
                className="rounded-lg bg-gold px-4 py-1.5 text-xs font-semibold text-obsidian"
              >
                Save Preferences
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
