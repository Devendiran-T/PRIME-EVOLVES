import { StatusBadge } from "../common/StatusBadge";

type BadgeVariant = "success" | "warning" | "danger" | "info" | "neutral";

const STATUS_MAP: Record<string, { label: string; variant: BadgeVariant }> = {
  ACTIVE: { label: "Active", variant: "success" },
  LOCKED: { label: "Locked", variant: "warning" },
  COMPLETED: { label: "Completed", variant: "info" },
  EXPIRED: { label: "Expired", variant: "danger" },
  CANCELLED: { label: "Cancelled", variant: "neutral" },
  UNDER_REVIEW: { label: "Under Review", variant: "warning" },
};

export function BonusStatusBadge({ status }: { status: string }) {
  const cfg = STATUS_MAP[status.toUpperCase()] ?? {
    label: status,
    variant: "neutral" as BadgeVariant,
  };
  return <StatusBadge label={cfg.label} variant={cfg.variant} />;
}
