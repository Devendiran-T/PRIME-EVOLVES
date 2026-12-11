import { motion, useReducedMotion } from "framer-motion";
import { ArrowUp } from "lucide-react";

interface CallButtonProps {
  disabled: boolean;
  loading: boolean;
  compact?: boolean;
  onClick: () => void;
}

export function CallButton({
  disabled,
  loading,
  compact = false,
  onClick,
}: CallButtonProps) {
  const prefersReducedMotion = useReducedMotion();

  return (
    <motion.button
      type="button"
      disabled={disabled || loading}
      onClick={onClick}
      aria-label="CALL / Higher"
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
      className={`pe-call-glow flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-b from-[#34CF9B] to-[#24A97C] font-bold uppercase tracking-wider text-[#050505] transition-all duration-150 hover:from-[#3EE0A9] hover:to-[#29BA89] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#C9A24B] disabled:cursor-not-allowed disabled:opacity-50 disabled:shadow-none ${
        compact ? "min-h-[44px] px-3 py-2.5 text-xs" : "min-h-[48px] px-4 py-3.5 text-sm"
      }`}
    >
      <ArrowUp className="h-4 w-4 stroke-[2.5]" />
      <span>{loading ? "Submitting..." : "CALL"}</span>
    </motion.button>
  );
}
