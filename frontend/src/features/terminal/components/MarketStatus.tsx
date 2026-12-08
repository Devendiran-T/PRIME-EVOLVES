import { AlertCircle, CheckCircle2, Loader2, WifiOff } from "lucide-react";
import type { MarketConnectionStatus } from "../types/terminal";

interface MarketStatusProps {
  status: MarketConnectionStatus;
}

const STATUS_META: Record<
  MarketConnectionStatus,
  { label: string; classes: string; icon: typeof CheckCircle2 }
> = {
  connected: {
    label: "Connected",
    classes: "bg-emerald-500/15 text-emerald-400 border-emerald-500/30",
    icon: CheckCircle2,
  },
  connecting: {
    label: "Connecting",
    classes: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    icon: Loader2,
  },
  delayed: {
    label: "Delayed",
    classes: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    icon: AlertCircle,
  },
  stale: {
    label: "Stale Feed",
    classes: "bg-amber-500/15 text-amber-300 border-amber-500/30",
    icon: AlertCircle,
  },
  disconnected: {
    label: "Disconnected",
    classes: "bg-rose-500/15 text-rose-400 border-rose-500/30",
    icon: WifiOff,
  },
  unavailable: {
    label: "Feed Unavailable",
    classes: "bg-slate-800 text-slate-300 border-borderSubtle",
    icon: WifiOff,
  },
};

export function MarketStatus({ status }: MarketStatusProps) {
  const meta = STATUS_META[status];
  const Icon = meta.icon;

  return (
    <span
      role="status"
      aria-label={`Market data status: ${meta.label}`}
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 text-[11px] font-medium ${meta.classes}`}
    >
      <Icon
        className={`h-3 w-3 ${status === "connecting" ? "animate-spin" : ""}`}
      />
      <span>{meta.label}</span>
    </span>
  );
}
