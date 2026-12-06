import { motion, useReducedMotion } from "framer-motion";
import { ArrowDown } from "lucide-react";

interface PutButtonProps {
  disabled: boolean;
  loading: boolean;
  onClick: () => void;
}

export function PutButton({ disabled, loading, onClick }: PutButtonProps) {
  const prefersReducedMotion = useReducedMotion();

  return (
    <motion.button
      type="button"
      disabled={disabled || loading}
      onClick={onClick}
      whileHover={prefersReducedMotion || disabled || loading ? undefined : { scale: 1.01 }}
      whileTap={prefersReducedMotion || disabled || loading ? undefined : { scale: 0.98 }}
      className="flex w-full items-center justify-center gap-2 rounded-xl bg-[#F05D5E] px-4 py-3.5 text-sm font-bold uppercase tracking-wider text-white shadow-[0_0_20px_rgba(240,93,94,0.2)] transition-all duration-200 hover:bg-[#f46f70] hover:shadow-[0_0_28px_rgba(240,93,94,0.4)] disabled:cursor-not-allowed disabled:opacity-50 disabled:shadow-none"
    >
      <ArrowDown className="h-4 w-4 stroke-[2.5]" />
      <span>{loading ? "Submitting..." : "PUT / Lower"}</span>
    </motion.button>
  );
}
