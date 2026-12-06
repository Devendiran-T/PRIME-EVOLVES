import { motion, useReducedMotion } from "framer-motion";
import { ArrowUp } from "lucide-react";

interface CallButtonProps {
  disabled: boolean;
  loading: boolean;
  onClick: () => void;
}

export function CallButton({ disabled, loading, onClick }: CallButtonProps) {
  const prefersReducedMotion = useReducedMotion();

  return (
    <motion.button
      type="button"
      disabled={disabled || loading}
      onClick={onClick}
      whileHover={prefersReducedMotion || disabled || loading ? undefined : { scale: 1.01 }}
      whileTap={prefersReducedMotion || disabled || loading ? undefined : { scale: 0.98 }}
      className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#20C997] px-4 py-3.5 text-sm font-bold uppercase tracking-wider text-[#050505] shadow-[0_0_20px_rgba(32,201,151,0.2)] transition-all duration-200 hover:bg-[#27dca6] hover:shadow-[0_0_28px_rgba(32,201,151,0.4)] disabled:cursor-not-allowed disabled:opacity-50 disabled:shadow-none"
    >
      <ArrowUp className="h-4 w-4 stroke-[2.5]" />
      <span>{loading ? "Submitting..." : "CALL / Higher"}</span>
    </motion.button>
  );
}
