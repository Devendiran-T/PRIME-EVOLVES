type BadgeVariant = "success" | "warning" | "danger" | "neutral" | "gold" | "info";

interface StatusBadgeProps {
  label: string;
  variant?: BadgeVariant;
}

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  success: "bg-[#20C997]/15 text-[#20C997] ring-[#20C997]/30",
  warning: "bg-amber-500/15 text-amber-300 ring-amber-500/30",
  danger: "bg-[#F05D5E]/15 text-[#F05D5E] ring-[#F05D5E]/30",
  neutral: "bg-zinc-800/80 text-[#A0A0A0] ring-[#292929]",
  gold: "bg-[#D6A94F]/15 text-[#F5D68B] ring-[#D6A94F]/35",
  info: "bg-sky-500/15 text-sky-300 ring-sky-500/30",
};

export function StatusBadge({ label, variant = "neutral" }: StatusBadgeProps) {
  return (
    <span
      className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-medium ring-1 ring-inset ${VARIANT_CLASSES[variant]}`}
    >
      {label}
    </span>
  );
}
