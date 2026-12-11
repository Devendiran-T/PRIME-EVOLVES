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
      whileHover={
        prefersReducedMotion || disabled || loading
          ? undefined
          : { y: -1, scale: 1.015 }
      }
      whileTap={
        prefersReducedMotion || disabled || loading
          ? undefined
          : { y: 2, scale: 0.975 }
      }
      className={`pe-put-glow flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-b from-[#EE6A58] to-[#D64B3A] font-bold uppercase tracking-wider text-white transition-all duration-150 hover:from-[#F67765] hover:to-[#E25645] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C9A24B] disabled:cursor-not-allowed disabled:opacity-50 disabled:shadow-none ${
        compact ? "min-h-[44px] px-3 py-2.5 text-xs" : "min-h-[48px] px-4 py-3.5 text-sm"
      }`}
    >
      <ArrowDown className="h-4 w-4 stroke-[2.5]" />
      <span>{loading ? "Submitting..." : "PUT"}</span>
    </motion.button>
  );
}
