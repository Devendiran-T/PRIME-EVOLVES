import { motion, useReducedMotion } from "framer-motion";
import { ArrowDown } from "lucide-react";

interface PutButtonProps {
  disabled: boolean;
  loading: boolean;
  compact?: boolean;
  onClick: () => void;
}

export function PutButton({
  disabled,
  loading,
  compact = false,
  onClick,
}: PutButtonProps) {
  const prefersReducedMotion = useReducedMotion();

  return (
    <motion.button
      type="button"
      disabled={disabled || loading}
      onClick={onClick}
      aria-label="PUT / Lower"
      whileHover={prefersReducedMotion || disabled || loading ? undefined : { scale: 1.01 }}
      whileTap={prefersReducedMotion || disabled || loading ? undefined : { scale: 0.98 }}
      className={`flex w-full items-center justify-center gap-2 rounded-xl bg-[#E5604F] font-bold uppercase tracking-wider text-white shadow-[0_0_20px_rgba(229,96,79,0.2)] transition-all duration-200 hover:bg-[#ed6f5f] hover:shadow-[0_0_28px_rgba(229,96,79,0.38)] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C9A24B] disabled:cursor-not-allowed disabled:opacity-50 disabled:shadow-none ${
        compact ? "min-h-[44px] px-3 py-2.5 text-xs" : "min-h-[48px] px-4 py-3.5 text-sm"
      }`}
    >
      <ArrowDown className="h-4 w-4 stroke-[2.5]" />
      <span>{loading ? "Submitting..." : "PUT"}</span>
    </motion.button>
  );
}
