import { StatusBadge } from "../common/StatusBadge";

type BadgeVariant = "success" | "warning" | "danger" | "info" | "neutral";

const STATUS_VARIANTS: Record<string, { label: string; variant: BadgeVariant }> = {
  CREATED: { label: "Created", variant: "neutral" },
  PENDING_PAYMENT: { label: "Pending Payment", variant: "warning" },
  CONFIRMED: { label: "Confirmed", variant: "info" },
  CREDITED: { label: "Credited", variant: "success" },
  FAILED: { label: "Failed", variant: "danger" },
  EXPIRED: { label: "Expired", variant: "danger" },
  CANCELLED: { label: "Cancelled", variant: "neutral" },
};

export function DepositStatusBadge({ status }: { status: string }) {
  const normalized = status.toUpperCase();
  const cfg = STATUS_VARIANTS[normalized] ?? {
    label: status,
    variant: "neutral" as BadgeVariant,
  };
  return <StatusBadge label={cfg.label} variant={cfg.variant} />;
}
