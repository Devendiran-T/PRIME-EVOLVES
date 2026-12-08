import { useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Download, Lock } from "lucide-react";
import { ErrorState } from "../../components/common/ErrorState";
import { PageHeader } from "../../components/common/PageHeader";
import { StatusBadge } from "../../components/common/StatusBadge";
import { adminService } from "../../services/adminService";
import { extractApiErrorMessage } from "../../services/apiClient";

export type AdminWorkspaceSection =
  | "verification"
  | "deposits"
  | "withdrawals"
  | "transactions"
  | "trading"
  | "notifications"
  | "support"
  | "settings"
  | "roles"
  | "audit-logs";

interface AdminOperationsWorkspaceProps {
  section: AdminWorkspaceSection;
  title: string;
  subtitle: string;
}

function triggerCsvDownload(csvText: string, filename: string) {
  const blob = new Blob([csvText], { type: "text/csv;charset=utf-8;" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function AdminOperationsWorkspace({
  section,
  title,
  subtitle,
}: AdminOperationsWorkspaceProps) {
  const queryClient = useQueryClient();
  const [reason, setReason] = useState("Verified via Admin Operations Console");
  const [feedback, setFeedback] = useState<string | null>(null);
  const [financeTab, setFinanceTab] = useState<"wallets" | "ledger" | "trades" | "promotions">(
    "wallets"
  );
  const [selectedTicketId, setSelectedTicketId] = useState<number | null>(null);
  const [ticketReply, setTicketReply] = useState("");
  const [internalNote, setInternalNote] = useState("");
  const [assignUserId, setAssignUserId] = useState("");
  const [assignRoleCode, setAssignRoleCode] = useState("ANALYST_READ_ONLY");

  const kycQuery = useQuery({
    queryKey: ["admin-kyc"],
    queryFn: () => adminService.listKycQueue(),
    enabled: section === "verification",
    retry: false,
  });

  const depositsQuery = useQuery({
    queryKey: ["admin-deposits"],
    queryFn: () => adminService.listDeposits(),
    enabled: section === "deposits",
    retry: false,
  });

  const withdrawalsQuery = useQuery({
    queryKey: ["admin-withdrawals"],
    queryFn: () => adminService.listWithdrawals(),
    enabled: section === "withdrawals",
    retry: false,
  });

  const walletsQuery = useQuery({
    queryKey: ["admin-wallets"],
    queryFn: () => adminService.listWallets(),
    enabled: section === "transactions" && financeTab === "wallets",
    retry: false,
  });

  const ledgerQuery = useQuery({
    queryKey: ["admin-ledger"],
    queryFn: () => adminService.listLedger(),
    enabled: section === "transactions" && financeTab === "ledger",
    retry: false,
  });

  const tradesQuery = useQuery({
    queryKey: ["admin-trades"],
    queryFn: () => adminService.listTrades(),
    enabled: section === "transactions" && financeTab === "trades",
    retry: false,
  });

  const promotionsQuery = useQuery({
    queryKey: ["admin-promotions"],
    queryFn: () => adminService.listPromotions(),
    enabled: section === "transactions" && financeTab === "promotions",
    retry: false,
  });

  const assetsQuery = useQuery({
    queryKey: ["admin-assets"],
    queryFn: () => adminService.listAssets(),
    enabled: section === "trading",
    retry: false,
  });

  const providersQuery = useQuery({
    queryKey: ["admin-providers"],
    queryFn: () => adminService.listProviders(),
    enabled: section === "trading",
    retry: false,
  });

  const deliveryLogsQuery = useQuery({
    queryKey: ["admin-delivery-logs"],
    queryFn: () => adminService.listDeliveryLogs(),
    enabled: section === "notifications",
    retry: false,
  });

  const ticketsQuery = useQuery({
    queryKey: ["admin-support-tickets"],
    queryFn: () => adminService.listSupportTickets(),
    enabled: section === "support",
    retry: false,
  });

  const ticketDetailQuery = useQuery({
    queryKey: ["admin-support-ticket-detail", selectedTicketId],
    queryFn: () => adminService.getSupportTicketDetail(selectedTicketId!),
    enabled: section === "support" && selectedTicketId !== null,
    retry: false,
  });

  const settingsQuery = useQuery({
    queryKey: ["admin-settings"],
    queryFn: () => adminService.getSettings(),
    enabled: section === "settings",
    retry: false,
  });

  const complianceGatesQuery = useQuery({
    queryKey: ["admin-compliance-gates"],
    queryFn: () => adminService.getComplianceGates(),
    enabled: section === "settings",
    retry: false,
  });

  const rolesQuery = useQuery({
    queryKey: ["admin-roles"],
    queryFn: () => adminService.getRoles(),
    enabled: section === "roles",
    retry: false,
  });

  const auditLogsQuery = useQuery({
    queryKey: ["admin-audit-logs"],
    queryFn: () => adminService.listAuditLogs(),
    enabled: section === "audit-logs",
    retry: false,
  });

  const kycMutation = useMutation({
    mutationFn: ({
      id,
      decision,
    }: {
      id: number;
      decision: "APPROVED" | "REJECTED" | "RESUBMISSION_REQUIRED";
    }) => adminService.reviewKyc(id, decision, reason),
    onSuccess: () => {
      setFeedback("KYC decision recorded and audited.");
      queryClient.invalidateQueries({ queryKey: ["admin-kyc"] });
    },
    onError: (err) => setFeedback(`Error: ${extractApiErrorMessage(err)}`),
  });

  const withdrawalMutation = useMutation({
    mutationFn: ({ id, decision }: { id: number; decision: "APPROVE" | "REJECT" | "HOLD" }) =>
      adminService.reviewWithdrawal(id, decision, reason),
    onSuccess: (res) => {
      setFeedback(
        `Withdrawal ${res.withdrawal_reference} -> ${res.status} (${res.reservation_state}).`
      );
      queryClient.invalidateQueries({ queryKey: ["admin-withdrawals"] });
    },
    onError: (err) => setFeedback(`Error: ${extractApiErrorMessage(err)}`),
  });

  const assetMutation = useMutation({
    mutationFn: ({ id, is_tradable }: { id: number; is_tradable: boolean }) =>
      adminService.patchAsset(id, { is_tradable }),
    onSuccess: (res) => {
      setFeedback(`Updated ${res.symbol} tradable=${String(res.is_tradable)}.`);
      queryClient.invalidateQueries({ queryKey: ["admin-assets"] });
    },
    onError: (err) => setFeedback(`Error: ${extractApiErrorMessage(err)}`),
  });

  const promoMutation = useMutation({
    mutationFn: ({ id, status }: { id: number; status: "ACTIVE" | "PAUSED" }) =>
      adminService.patchPromotion(id, status, reason),
    onSuccess: () => {
      setFeedback("Promotion campaign status updated.");
      queryClient.invalidateQueries({ queryKey: ["admin-promotions"] });
    },
    onError: (err) => setFeedback(`Error: ${extractApiErrorMessage(err)}`),
  });

  const replyMutation = useMutation({
    mutationFn: ({ id, msg, isInternal }: { id: number; msg: string; isInternal: boolean }) =>
      isInternal
        ? adminService.addInternalNote(id, msg)
        : adminService.replySupportTicket(id, msg),
    onSuccess: (_res, vars) => {
      setFeedback(
        vars.isInternal
          ? "Internal staff note saved (hidden from end user)."
          : "Public reply sent to user."
      );
      setTicketReply("");
      setInternalNote("");
      queryClient.invalidateQueries({ queryKey: ["admin-support-ticket-detail", vars.id] });
      queryClient.invalidateQueries({ queryKey: ["admin-support-tickets"] });
    },
    onError: (err) => setFeedback(`Error: ${extractApiErrorMessage(err)}`),
  });

  const flagMutation = useMutation({
    mutationFn: ({ flagKey, isEnabled }: { flagKey: string; isEnabled: boolean }) =>
      adminService.patchFeatureFlag(flagKey, isEnabled, reason),
    onSuccess: (res) => {
      setFeedback(`Flag ${res.flag_key} set to ${String(res.is_enabled)}.`);
      queryClient.invalidateQueries({ queryKey: ["admin-settings"] });
    },
    onError: (err) => setFeedback(`Error: ${extractApiErrorMessage(err)}`),
  });

  const assignRoleMutation = useMutation({
    mutationFn: () =>
      adminService.assignRole(Number(assignUserId), assignRoleCode, reason),
    onSuccess: (res) => {
      setFeedback(`Assigned ${res.role_code} to user #${res.user_id}.`);
      setAssignUserId("");
    },
    onError: (err) => setFeedback(`Error: ${extractApiErrorMessage(err)}`),
  });

  const exportMutation = useMutation({
    mutationFn: (reportType: "TRADES" | "AUDIT" | "WITHDRAWALS" | "DEPOSITS") =>
      adminService.exportReport(reportType),
    onSuccess: (csvText, reportType) => {
      triggerCsvDownload(csvText, `prime-admin-${reportType.toLowerCase()}.csv`);
      setFeedback(`Exported ${reportType} CSV report.`);
    },
    onError: (err) => setFeedback(`Export error: ${extractApiErrorMessage(err)}`),
  });

  const activeError =
    kycQuery.error ||
    depositsQuery.error ||
    withdrawalsQuery.error ||
    walletsQuery.error ||
    ledgerQuery.error ||
    tradesQuery.error ||
    promotionsQuery.error ||
    assetsQuery.error ||
    providersQuery.error ||
    deliveryLogsQuery.error ||
    ticketsQuery.error ||
    settingsQuery.error ||
    rolesQuery.error ||
    auditLogsQuery.error;

  return (
    <div className="space-y-6">
      <PageHeader
        title={title}
        subtitle={subtitle}
        badge={<StatusBadge label="OPS CONSOLE" variant="gold" />}
        actions={
          <div className="flex flex-wrap gap-2">
            {(section === "deposits" ||
              section === "withdrawals" ||
              section === "transactions" ||
              section === "audit-logs") && (
              <button
                type="button"
                onClick={() =>
                  exportMutation.mutate(
                    section === "deposits"
                      ? "DEPOSITS"
                      : section === "withdrawals"
                        ? "WITHDRAWALS"
                        : section === "transactions"
                          ? "TRADES"
                          : "AUDIT"
                  )
                }
                className="inline-flex items-center gap-1.5 rounded-lg border border-border bg-panel px-3 py-1.5 text-xs font-semibold text-zinc-200 hover:border-amber-500/40"
              >
                <Download className="h-3.5 w-3.5" />
                Export CSV
              </button>
            )}
          </div>
        }
      />

      {(section === "verification" ||
        section === "withdrawals" ||
        section === "transactions" ||
        section === "settings" ||
        section === "roles") && (
        <div className="rounded-xl border border-border bg-panel p-4">
          <label className="block text-[11px] font-semibold uppercase tracking-wider text-textSecondary">
            Audit Reason / Review Note
          </label>
          <input
            type="text"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
            className="mt-1.5 w-full rounded-lg border border-border bg-background px-3 py-2 text-xs text-white"
          />
        </div>
      )}

      {feedback && (
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-2.5 text-xs text-amber-200">
          {feedback}
        </div>
      )}

      {activeError && (
        <ErrorState
          title="Permission or data error"
          message={extractApiErrorMessage(activeError)}
        />
      )}

      {/* KYC VERIFICATION */}
      {section === "verification" && (
        <div className="overflow-x-auto rounded-xl border border-border bg-panel">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border text-[11px] uppercase text-textSecondary">
              <tr>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Document</th>
                <th className="px-4 py-3">Country</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/60">
              {(kycQuery.data ?? []).map((item) => (
                <tr key={item.id}>
                  <td className="px-4 py-3">
                    <p className="font-semibold text-white">{item.full_name}</p>
                    <p className="text-[11px] text-textSecondary">{item.email}</p>
                  </td>
                  <td className="px-4 py-3 text-zinc-300">{item.document_type}</td>
                  <td className="px-4 py-3 text-zinc-300">{item.country}</td>
                  <td className="px-4 py-3">
                    <StatusBadge
                      label={item.verification_status}
                      variant={
                        item.verification_status === "APPROVED"
                          ? "success"
                          : item.verification_status === "REJECTED"
                            ? "warning"
                            : "gold"
                      }
                    />
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1.5">
                      <button
                        type="button"
                        onClick={() => kycMutation.mutate({ id: item.id, decision: "APPROVED" })}
                        className="rounded border border-emerald-500/40 bg-emerald-500/10 px-2 py-1 text-[11px] text-emerald-300"
                      >
                        Approve
                      </button>
                      <button
                        type="button"
                        onClick={() =>
                          kycMutation.mutate({ id: item.id, decision: "RESUBMISSION_REQUIRED" })
                        }
                        className="rounded border border-amber-500/40 bg-amber-500/10 px-2 py-1 text-[11px] text-amber-300"
                      >
                        Resubmit
                      </button>
                      <button
                        type="button"
                        onClick={() => kycMutation.mutate({ id: item.id, decision: "REJECTED" })}
                        className="rounded border border-rose-500/40 bg-rose-500/10 px-2 py-1 text-[11px] text-rose-300"
                      >
                        Reject
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {!kycQuery.isLoading && (kycQuery.data ?? []).length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-textSecondary">
                    No KYC submissions in queue.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* DEPOSITS */}
      {section === "deposits" && (
        <div className="overflow-x-auto rounded-xl border border-border bg-panel">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border text-[11px] uppercase text-textSecondary">
              <tr>
                <th className="px-4 py-3">Reference</th>
                <th className="px-4 py-3">User ID</th>
                <th className="px-4 py-3">Amount</th>
                <th className="px-4 py-3">Environment</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/60">
              {(depositsQuery.data ?? []).map((d) => (
                <tr key={d.id}>
                  <td className="px-4 py-3 font-mono text-white">{d.deposit_reference}</td>
                  <td className="px-4 py-3 text-zinc-300">#{d.user_id}</td>
                  <td className="px-4 py-3 font-mono text-emerald-300">
                    {d.requested_amount} {d.currency}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge label={d.environment} variant="gold" />
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge label={d.status} variant="neutral" />
                  </td>
                </tr>
              ))}
              {!depositsQuery.isLoading && (depositsQuery.data ?? []).length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-textSecondary">
                    No sandbox deposits recorded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* WITHDRAWALS */}
      {section === "withdrawals" && (
        <div className="overflow-x-auto rounded-xl border border-border bg-panel">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border text-[11px] uppercase text-textSecondary">
              <tr>
                <th className="px-4 py-3">Reference</th>
                <th className="px-4 py-3">User</th>
                <th className="px-4 py-3">Amount / Payout</th>
                <th className="px-4 py-3">Destination</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Review Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/60">
              {(withdrawalsQuery.data ?? []).map((w) => (
                <tr key={w.id}>
                  <td className="px-4 py-3 font-mono text-white">{w.withdrawal_reference}</td>
                  <td className="px-4 py-3 text-zinc-300">#{w.user_id}</td>
                  <td className="px-4 py-3 font-mono text-zinc-200">
                    {w.requested_amount} → {w.final_payout_amount} {w.currency}
                  </td>
                  <td className="px-4 py-3 font-mono text-textSecondary">
                    {w.masked_destination || "—"}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge
                      label={w.status}
                      variant={
                        w.status === "COMPLETED" || w.status === "APPROVED"
                          ? "success"
                          : w.status === "REJECTED"
                            ? "warning"
                            : "gold"
                      }
                    />
                  </td>
                  <td className="px-4 py-3">
                    <div className="flex flex-wrap gap-1.5">
                      <button
                        type="button"
                        onClick={() => withdrawalMutation.mutate({ id: w.id, decision: "APPROVE" })}
                        className="rounded border border-emerald-500/40 bg-emerald-500/10 px-2 py-1 text-[11px] text-emerald-300"
                      >
                        Approve
                      </button>
                      <button
                        type="button"
                        onClick={() => withdrawalMutation.mutate({ id: w.id, decision: "HOLD" })}
                        className="rounded border border-amber-500/40 bg-amber-500/10 px-2 py-1 text-[11px] text-amber-300"
                      >
                        Hold
                      </button>
                      <button
                        type="button"
                        onClick={() => withdrawalMutation.mutate({ id: w.id, decision: "REJECT" })}
                        className="rounded border border-rose-500/40 bg-rose-500/10 px-2 py-1 text-[11px] text-rose-300"
                      >
                        Reject & Release
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {!withdrawalsQuery.isLoading && (withdrawalsQuery.data ?? []).length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-textSecondary">
                    No sandbox withdrawals recorded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* TRANSACTIONS: WALLETS, LEDGER, TRADES, PROMOTIONS */}
      {section === "transactions" && (
        <div className="space-y-4">
          <div className="flex flex-wrap gap-2">
            {(["wallets", "ledger", "trades", "promotions"] as const).map((tab) => (
              <button
                key={tab}
                type="button"
                onClick={() => setFinanceTab(tab)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold capitalize ${
                  financeTab === tab
                    ? "bg-amber-500/20 text-amber-300 border border-amber-500/40"
                    : "bg-panel text-textSecondary border border-border"
                }`}
              >
                {tab}
              </button>
            ))}
          </div>

          {financeTab === "wallets" && (
            <div className="overflow-x-auto rounded-xl border border-border bg-panel">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-border text-[11px] uppercase text-textSecondary">
                  <tr>
                    <th className="px-4 py-3">Wallet ID</th>
                    <th className="px-4 py-3">User ID</th>
                    <th className="px-4 py-3">Available</th>
                    <th className="px-4 py-3">Reserved</th>
                    <th className="px-4 py-3">Total (Read-Only)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/60">
                  {(walletsQuery.data ?? []).map((w) => (
                    <tr key={w.id}>
                      <td className="px-4 py-3 font-mono text-textSecondary">#{w.id}</td>
                      <td className="px-4 py-3 text-white">User #{w.user_id}</td>
                      <td className="px-4 py-3 font-mono text-emerald-300">
                        {w.available_balance} {w.currency}
                      </td>
                      <td className="px-4 py-3 font-mono text-amber-300">{w.reserved_balance}</td>
                      <td className="px-4 py-3 font-mono text-white">{w.total_balance}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {financeTab === "ledger" && (
            <div className="overflow-x-auto rounded-xl border border-border bg-panel">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-border text-[11px] uppercase text-textSecondary">
                  <tr>
                    <th className="px-4 py-3">Reference</th>
                    <th className="px-4 py-3">User</th>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">Amount</th>
                    <th className="px-4 py-3">Balance After</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/60">
                  {(ledgerQuery.data ?? []).map((entry) => (
                    <tr key={entry.id}>
                      <td className="px-4 py-3 font-mono text-white">{entry.reference}</td>
                      <td className="px-4 py-3 text-zinc-300">#{entry.user_id}</td>
                      <td className="px-4 py-3">
                        <StatusBadge label={entry.entry_type} variant="neutral" />
                      </td>
                      <td className="px-4 py-3 font-mono text-zinc-200">{entry.amount}</td>
                      <td className="px-4 py-3 font-mono text-emerald-300">{entry.balance_after}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {financeTab === "trades" && (
            <div className="overflow-x-auto rounded-xl border border-border bg-panel">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-border text-[11px] uppercase text-textSecondary">
                  <tr>
                    <th className="px-4 py-3">Trade Ref (Immutable)</th>
                    <th className="px-4 py-3">User</th>
                    <th className="px-4 py-3">Market</th>
                    <th className="px-4 py-3">Direction</th>
                    <th className="px-4 py-3">Amount</th>
                    <th className="px-4 py-3">Status / Result</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/60">
                  {(tradesQuery.data ?? []).map((t) => (
                    <tr key={t.id}>
                      <td className="px-4 py-3 font-mono text-white">{t.trade_reference}</td>
                      <td className="px-4 py-3 text-zinc-300">#{t.user_id}</td>
                      <td className="px-4 py-3">
                        <StatusBadge label={t.market_type} variant="neutral" />
                      </td>
                      <td className="px-4 py-3 text-zinc-200">{t.direction}</td>
                      <td className="px-4 py-3 font-mono text-white">${t.amount}</td>
                      <td className="px-4 py-3">
                        <StatusBadge
                          label={t.result ?? t.status}
                          variant={t.result === "WIN" ? "success" : "neutral"}
                        />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {financeTab === "promotions" && (
            <div className="overflow-x-auto rounded-xl border border-border bg-panel">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-border text-[11px] uppercase text-textSecondary">
                  <tr>
                    <th className="px-4 py-3">Campaign</th>
                    <th className="px-4 py-3">Type</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border/60">
                  {(promotionsQuery.data ?? []).map((p) => (
                    <tr key={p.id}>
                      <td className="px-4 py-3">
                        <p className="font-semibold text-white">{p.title}</p>
                        <p className="font-mono text-[11px] text-textSecondary">{p.campaign_code}</p>
                      </td>
                      <td className="px-4 py-3 text-zinc-300">{p.campaign_type}</td>
                      <td className="px-4 py-3">
                        <StatusBadge
                          label={p.status}
                          variant={p.status === "ACTIVE" ? "success" : "warning"}
                        />
                      </td>
                      <td className="px-4 py-3">
                        <div className="flex gap-1.5">
                          <button
                            type="button"
                            onClick={() => promoMutation.mutate({ id: p.id, status: "ACTIVE" })}
                            className="rounded border border-emerald-500/40 bg-emerald-500/10 px-2 py-1 text-[11px] text-emerald-300"
                          >
                            Activate
                          </button>
                          <button
                            type="button"
                            onClick={() => promoMutation.mutate({ id: p.id, status: "PAUSED" })}
                            className="rounded border border-amber-500/40 bg-amber-500/10 px-2 py-1 text-[11px] text-amber-300"
                          >
                            Pause
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      )}

      {/* TRADING CONFIGURATION: ASSETS & PROVIDERS */}
      {section === "trading" && (
        <div className="space-y-6">
          <div className="rounded-xl border border-border bg-panel p-4">
            <h3 className="mb-3 text-sm font-semibold text-white">
              Market Providers (LIVE & OTC Isolated)
            </h3>
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {(providersQuery.data ?? []).map((p) => (
                <div
                  key={p.id}
                  className="flex items-center justify-between rounded-lg border border-border/70 bg-background/60 p-3"
                >
                  <div>
                    <p className="text-xs font-semibold text-white">{p.provider_name}</p>
                    <p className="font-mono text-[11px] text-textSecondary">
                      {p.provider_code} · {p.provider_type} · {p.environment}
                    </p>
                  </div>
                  <StatusBadge
                    label={p.is_enabled ? "ENABLED" : "DISABLED"}
                    variant={p.is_enabled ? "success" : "warning"}
                  />
                </div>
              ))}
            </div>
          </div>

          <div className="overflow-x-auto rounded-xl border border-border bg-panel">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-border text-[11px] uppercase text-textSecondary">
                <tr>
                  <th className="px-4 py-3">Symbol</th>
                  <th className="px-4 py-3">Class / Market</th>
                  <th className="px-4 py-3">Tradable</th>
                  <th className="px-4 py-3">Toggle</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/60">
                {(assetsQuery.data ?? []).map((a) => (
                  <tr key={a.id}>
                    <td className="px-4 py-3">
                      <p className="font-mono font-semibold text-white">{a.symbol}</p>
                      <p className="text-[11px] text-textSecondary">{a.display_name}</p>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge
                        label={a.asset_class ? `${a.asset_class} · ${a.market_type}` : a.market_type}
                        variant={a.market_type === "LIVE" ? "success" : "gold"}
                      />
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge
                        label={a.is_tradable ? "TRADABLE" : "PAUSED"}
                        variant={a.is_tradable ? "success" : "warning"}
                      />
                    </td>
                    <td className="px-4 py-3">
                      <button
                        type="button"
                        onClick={() =>
                          assetMutation.mutate({ id: a.id, is_tradable: !a.is_tradable })
                        }
                        className="rounded border border-border bg-background px-2.5 py-1 text-[11px] text-zinc-200 hover:border-amber-500/40"
                      >
                        {a.is_tradable ? "Pause Trading" : "Enable Trading"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* NOTIFICATIONS DELIVERY LOGS */}
      {section === "notifications" && (
        <div className="overflow-x-auto rounded-xl border border-border bg-panel">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border text-[11px] uppercase text-textSecondary">
              <tr>
                <th className="px-4 py-3">Channel</th>
                <th className="px-4 py-3">Recipient</th>
                <th className="px-4 py-3">Subject</th>
                <th className="px-4 py-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/60">
              {(deliveryLogsQuery.data ?? []).map((log) => (
                <tr key={log.id}>
                  <td className="px-4 py-3 font-mono text-white">{log.channel}</td>
                  <td className="px-4 py-3 text-zinc-300">{log.recipient}</td>
                  <td className="px-4 py-3 text-zinc-200">{log.subject}</td>
                  <td className="px-4 py-3">
                    <StatusBadge label={log.status} variant="neutral" />
                  </td>
                </tr>
              ))}
              {!deliveryLogsQuery.isLoading && (deliveryLogsQuery.data ?? []).length === 0 && (
                <tr>
                  <td colSpan={4} className="px-4 py-8 text-center text-textSecondary">
                    No notification delivery logs recorded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {/* SUPPORT TICKETS */}
      {section === "support" && (
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
          <div className="overflow-x-auto rounded-xl border border-border bg-panel">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-border text-[11px] uppercase text-textSecondary">
                <tr>
                  <th className="px-4 py-3">Ticket</th>
                  <th className="px-4 py-3">Priority</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border/60">
                {(ticketsQuery.data ?? []).map((t) => (
                  <tr
                    key={t.id}
                    onClick={() => setSelectedTicketId(t.id)}
                    className={`cursor-pointer hover:bg-background/60 ${
                      selectedTicketId === t.id ? "bg-amber-500/10" : ""
                    }`}
                  >
                    <td className="px-4 py-3">
                      <p className="font-semibold text-white">{t.subject}</p>
                      <p className="font-mono text-[11px] text-textSecondary">
                        {t.ticket_reference} · User #{t.user_id}
                      </p>
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge label={t.priority} variant="gold" />
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge label={t.status} variant="neutral" />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="rounded-xl border border-border bg-panel p-4 space-y-4">
            {ticketDetailQuery.data ? (
              <>
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-semibold text-white">
                      {ticketDetailQuery.data.subject}
                    </h3>
                    <p className="font-mono text-[11px] text-textSecondary">
                      {ticketDetailQuery.data.ticket_reference}
                    </p>
                  </div>
                  <StatusBadge label={ticketDetailQuery.data.status} variant="gold" />
                </div>

                <div className="max-h-64 space-y-2 overflow-y-auto pr-1">
                  {ticketDetailQuery.data.messages.map((m) => (
                    <div
                      key={m.id}
                      className={`rounded-lg border p-2.5 text-xs ${
                        m.is_internal
                          ? "border-amber-500/40 bg-amber-500/10 text-amber-100"
                          : "border-border bg-background/70 text-zinc-200"
                      }`}
                    >
                      <div className="mb-1 flex items-center justify-between text-[10px] text-textSecondary">
                        <span>
                          {m.sender_type} {m.is_internal ? "(INTERNAL NOTE — HIDDEN FROM USER)" : ""}
                        </span>
                      </div>
                      <p>{m.message}</p>
                    </div>
                  ))}
                </div>

                <div className="space-y-2 border-t border-border pt-3">
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={ticketReply}
                      onChange={(e) => setTicketReply(e.target.value)}
                      placeholder="Public reply visible to user..."
                      className="flex-1 rounded-lg border border-border bg-background px-3 py-1.5 text-xs text-white"
                    />
                    <button
                      type="button"
                      onClick={() =>
                        ticketReply.trim() &&
                        replyMutation.mutate({
                          id: ticketDetailQuery.data!.id,
                          msg: ticketReply.trim(),
                          isInternal: false,
                        })
                      }
                      className="rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white"
                    >
                      Reply
                    </button>
                  </div>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={internalNote}
                      onChange={(e) => setInternalNote(e.target.value)}
                      placeholder="Internal staff note (hidden from user)..."
                      className="flex-1 rounded-lg border border-amber-500/30 bg-background px-3 py-1.5 text-xs text-white"
                    />
                    <button
                      type="button"
                      onClick={() =>
                        internalNote.trim() &&
                        replyMutation.mutate({
                          id: ticketDetailQuery.data!.id,
                          msg: internalNote.trim(),
                          isInternal: true,
                        })
                      }
                      className="rounded-lg border border-amber-500/40 bg-amber-500/20 px-3 py-1.5 text-xs font-semibold text-amber-200"
                    >
                      Internal Note
                    </button>
                  </div>
                </div>
              </>
            ) : (
              <p className="py-12 text-center text-xs text-textSecondary">
                Select a support ticket on the left to view replies, internal notes, and actions.
              </p>
            )}
          </div>
        </div>
      )}

      {/* SETTINGS & FEATURE FLAGS */}
      {section === "settings" && settingsQuery.data && (
        <div className="space-y-4">
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-4">
            <div className="flex items-center gap-2 text-xs font-semibold text-amber-200">
              <Lock className="h-4 w-4 text-amber-400" />
              <span>Real-Money Safety Gates (Immutable in Sandbox/Demo Mode)</span>
            </div>
            <div className="mt-3 grid grid-cols-2 gap-3 md:grid-cols-4 text-xs">
              {Object.entries(settingsQuery.data.real_money_gates).map(([k, v]) => (
                <div key={k} className="rounded-lg border border-amber-500/20 bg-background/60 p-2.5">
                  <p className="font-mono text-[11px] text-zinc-400">{k}</p>
                  <p className="mt-1 font-mono font-bold text-amber-300">{String(v)}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-border bg-panel divide-y divide-border/60">
            {settingsQuery.data.feature_flags.map((flag) => (
              <div key={flag.flag_key} className="flex items-center justify-between gap-4 p-4">
                <div>
                  <p className="font-mono text-xs font-semibold text-white">{flag.flag_key}</p>
                  <p className="text-[11px] text-textSecondary">{flag.description}</p>
                </div>
                <button
                  type="button"
                  onClick={() =>
                    flagMutation.mutate({
                      flagKey: flag.flag_key,
                      isEnabled: !flag.is_enabled,
                    })
                  }
                  className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${
                    flag.is_enabled
                      ? "border border-emerald-500/40 bg-emerald-500/15 text-emerald-300"
                      : "border border-border bg-background text-zinc-300"
                  }`}
                >
                  {flag.is_enabled ? "ENABLED" : "DISABLED"}
                </button>
              </div>
            ))}
          </div>

          {complianceGatesQuery.data && (
            <div className="rounded-xl border border-border bg-panel p-4 space-y-3">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-sm font-semibold text-white">
                    Compliance & Jurisdiction Release Gates
                  </h3>
                  <p className="text-[11px] text-textSecondary">
                    Read-only legal & regulatory approval gates (cannot be unlocked by software admins).
                  </p>
                </div>
                <StatusBadge
                  label={
                    complianceGatesQuery.data.real_money_ready
                      ? "REAL MONEY APPROVED"
                      : "LEGAL REVIEW REQUIRED"
                  }
                  variant={complianceGatesQuery.data.real_money_ready ? "success" : "gold"}
                />
              </div>
              <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                {complianceGatesQuery.data.gates.map((gate) => (
                  <div
                    key={gate.gate_code}
                    className="rounded-lg border border-border/70 bg-background/60 p-3 space-y-1"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-[11px] font-semibold text-white">
                        {gate.gate_code}
                      </span>
                      <StatusBadge
                        label={gate.approval_status}
                        variant={gate.is_approved ? "success" : "warning"}
                      />
                    </div>
                    <p className="text-xs text-zinc-200">{gate.gate_name}</p>
                    <p className="text-[11px] text-textSecondary">{gate.jurisdiction}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      {/* ROLES & PERMISSIONS */}
      {section === "roles" && rolesQuery.data && (
        <div className="space-y-4">
          <div className="rounded-xl border border-border bg-panel p-4 flex flex-wrap items-end gap-3">
            <div>
              <label className="block text-[11px] text-textSecondary">Target User ID</label>
              <input
                type="number"
                value={assignUserId}
                onChange={(e) => setAssignUserId(e.target.value)}
                placeholder="e.g. 2"
                className="mt-1 w-32 rounded-lg border border-border bg-background px-3 py-1.5 text-xs text-white"
              />
            </div>
            <div>
              <label className="block text-[11px] text-textSecondary">Admin Role</label>
              <select
                value={assignRoleCode}
                onChange={(e) => setAssignRoleCode(e.target.value)}
                className="mt-1 rounded-lg border border-border bg-background px-3 py-1.5 text-xs text-white"
              >
                {rolesQuery.data.roles.map((r) => (
                  <option key={r.role_code} value={r.role_code}>
                    {r.role_code} — {r.role_name}
                  </option>
                ))}
              </select>
            </div>
            <button
              type="button"
              onClick={() => assignUserId && assignRoleMutation.mutate()}
              className="rounded-lg bg-amber-500 px-3 py-1.5 text-xs font-semibold text-black"
            >
              Assign Role
            </button>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            {rolesQuery.data.roles.map((role) => (
              <div key={role.role_code} className="rounded-xl border border-border bg-panel p-4">
                <div className="flex items-center justify-between">
                  <p className="text-sm font-semibold text-white">{role.role_name}</p>
                  <StatusBadge label={role.role_code} variant="gold" />
                </div>
                <p className="mt-1 text-xs text-textSecondary">{role.description}</p>
                <div className="mt-3 flex flex-wrap gap-1">
                  {role.permissions.map((perm) => (
                    <span
                      key={perm}
                      className="rounded bg-background px-1.5 py-0.5 font-mono text-[10px] text-zinc-300"
                    >
                      {perm}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* AUDIT LOGS */}
      {section === "audit-logs" && (
        <div className="overflow-x-auto rounded-xl border border-border bg-panel">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-border text-[11px] uppercase text-textSecondary">
              <tr>
                <th className="px-4 py-3">Audit Ref</th>
                <th className="px-4 py-3">Actor / Role</th>
                <th className="px-4 py-3">Action</th>
                <th className="px-4 py-3">Target</th>
                <th className="px-4 py-3">Reason</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border/60">
              {(auditLogsQuery.data ?? []).map((log) => (
                <tr key={log.audit_reference}>
                  <td className="px-4 py-3 font-mono text-white">{log.audit_reference}</td>
                  <td className="px-4 py-3 text-zinc-300">
                    #{log.actor_user_id} ({log.role_name})
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge label={log.action} variant="gold" />
                  </td>
                  <td className="px-4 py-3 font-mono text-zinc-300">
                    {log.target_entity}#{log.target_id ?? "—"}
                  </td>
                  <td className="px-4 py-3 text-textSecondary">{log.reason ?? "—"}</td>
                </tr>
              ))}
              {!auditLogsQuery.isLoading && (auditLogsQuery.data ?? []).length === 0 && (
                <tr>
                  <td colSpan={5} className="px-4 py-8 text-center text-textSecondary">
                    No administrative audit entries recorded yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
