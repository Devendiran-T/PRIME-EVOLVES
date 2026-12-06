import { motion, useReducedMotion } from "framer-motion";
import type { ReactNode } from "react";

interface FloatingElementsProps {
  children: ReactNode;
  className?: string;
}

export function FloatingElements({
  children,
  className = "",
}: FloatingElementsProps) {
  const prefersReducedMotion = useReducedMotion();
  if (prefersReducedMotion) {
    return <div className={className}>{children}</div>;
  }

  return (
    <motion.div
      animate={{ y: [0, -8, 0] }}
      transition={{ duration: 6, repeat: Infinity, ease: "easeInOut" }}
      className={className}
    >
      {children}
    </motion.div>
  );
}
