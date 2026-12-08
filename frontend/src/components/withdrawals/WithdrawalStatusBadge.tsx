import { StatusBadge } from "../common/StatusBadge";

type BadgeVariant = "success" | "warning" | "danger" | "info" | "neutral";

const STATUS_MAP: Record<string, { label: string; variant: BadgeVariant }> = {
  REQUESTED: { label: "Requested", variant: "neutral" },
  PENDING_VERIFICATION: { label: "Pending Verification", variant: "warning" },
  UNDER_REVIEW: { label: "Under Review", variant: "info" },
  APPROVED: { label: "Approved", variant: "info" },
  PROCESSING: { label: "Processing", variant: "warning" },
  COMPLETED: { label: "Completed", variant: "success" },
  REJECTED: { label: "Rejected", variant: "danger" },
  FAILED: { label: "Failed", variant: "danger" },
  CANCELLED: { label: "Cancelled", variant: "neutral" },
  ON_HOLD: { label: "On Hold", variant: "warning" },
  EXPIRED: { label: "Expired", variant: "danger" },
};

export function WithdrawalStatusBadge({ status }: { status: string }) {
  const cfg = STATUS_MAP[status.toUpperCase()] ?? {
    label: status,
    variant: "neutral" as BadgeVariant,
  };
  return <StatusBadge label={cfg.label} variant={cfg.variant} />;
}
