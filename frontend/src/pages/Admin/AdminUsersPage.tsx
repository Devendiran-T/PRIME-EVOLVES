import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { DataTable, type DataTableColumn } from "../../components/common/DataTable";
import { ErrorState } from "../../components/common/ErrorState";
import { PageHeader } from "../../components/common/PageHeader";
import { StatusBadge } from "../../components/common/StatusBadge";
import { adminService } from "../../services/adminService";
import { extractApiErrorMessage } from "../../services/apiClient";
import type { AuthUser } from "../../types/auth";

export function AdminUsersPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState("");
  const [reason, setReason] = useState("Operational compliance review");
  const [feedback, setFeedback] = useState<string | null>(null);

  const usersQuery = useQuery({
    queryKey: ["admin-users"],
    queryFn: () => adminService.listUsers(),
    retry: false,
  });

  const statusMutation = useMutation({
    mutationFn: ({ userId, nextStatus }: { userId: number; nextStatus: "ACTIVE" | "SUSPENDED" }) =>
      adminService.updateUserStatus(userId, nextStatus, reason.trim() || "Operational review"),
    onSuccess: (res) => {
      setFeedback(`Updated user #${res.user_id} status to ${res.status} (logged to audit trail).`);
      queryClient.invalidateQueries({ queryKey: ["admin-users"] });
    },
    onError: (err) => {
      setFeedback(`Action blocked: ${extractApiErrorMessage(err)}`);
    },
  });

  const filteredUsers = (usersQuery.data ?? []).filter((u) => {
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return (
      u.email.toLowerCase().includes(q) ||
      u.full_name.toLowerCase().includes(q) ||
      String(u.id) === q
    );
  });

  const columns: DataTableColumn<AuthUser>[] = [
    {
      key: "id",
      header: "ID",
      render: (u) => <span className="font-mono text-textSecondary">#{u.id}</span>,
    },
    {
      key: "name",
      header: "User",
      render: (u) => (
        <div>
          <p className="font-semibold text-white">{u.full_name}</p>
          <p className="text-[11px] text-textSecondary">{u.email}</p>
        </div>
      ),
    },
    {
      key: "country",
      header: "Country",
      render: (u) => <span className="text-zinc-300">{u.country ?? "—"}</span>,
    },
    {
      key: "roles",
      header: "Roles",
      render: (u) => (
        <div className="flex flex-wrap gap-1">
          {u.roles.map((r) => (
            <StatusBadge
              key={r}
              label={r}
              variant={r === "USER" ? "neutral" : "gold"}
            />
          ))}
        </div>
      ),
    },
    {
      key: "status",
      header: "Status",
      render: (u) => (
        <StatusBadge
          label={u.status}
          variant={u.status === "ACTIVE" ? "success" : "warning"}
        />
      ),
    },
    {
      key: "actions",
      header: "Actions",
      render: (u) => (
        <div className="flex items-center gap-2">
          {u.status === "ACTIVE" ? (
            <button
              type="button"
              disabled={statusMutation.isPending}
              onClick={() => statusMutation.mutate({ userId: u.id, nextStatus: "SUSPENDED" })}
              className="rounded-md border border-rose-500/40 bg-rose-500/10 px-2.5 py-1 text-[11px] font-semibold text-rose-300 hover:bg-rose-500/20 disabled:opacity-50"
            >
              Suspend
            </button>
          ) : (
            <button
              type="button"
              disabled={statusMutation.isPending}
              onClick={() => statusMutation.mutate({ userId: u.id, nextStatus: "ACTIVE" })}
              className="rounded-md border border-emerald-500/40 bg-emerald-500/10 px-2.5 py-1 text-[11px] font-semibold text-emerald-300 hover:bg-emerald-500/20 disabled:opacity-50"
            >
              Reactivate
            </button>
          )}
        </div>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="User Management"
        subtitle="Role-protected directory of platform accounts with audited status controls."
        badge={<StatusBadge label="ADMIN RBAC" variant="gold" />}
      />

      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-border bg-panel p-4">
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search by email, name, or ID..."
          className="min-w-[220px] flex-1 rounded-lg border border-border bg-background px-3 py-2 text-xs text-white placeholder:text-zinc-500"
        />
        <input
          type="text"
          value={reason}
          onChange={(e) => setReason(e.target.value)}
          placeholder="Audit reason for status change..."
          className="min-w-[240px] flex-1 rounded-lg border border-border bg-background px-3 py-2 text-xs text-white placeholder:text-zinc-500"
        />
      </div>

      {feedback && (
        <div className="rounded-lg border border-border bg-panel px-4 py-2.5 text-xs text-zinc-200">
          {feedback}
        </div>
      )}

      {usersQuery.isError && (
        <ErrorState
          title="Unable to load users"
          message={extractApiErrorMessage(usersQuery.error)}
          onRetry={() => usersQuery.refetch()}
        />
      )}

      <DataTable
        columns={columns}
        rows={filteredUsers}
        rowKey={(u) => u.id}
        isLoading={usersQuery.isLoading}
        emptyTitle="No users found"
        emptyDescription="Registered platform users will appear here."
      />
    </div>
  );
}
