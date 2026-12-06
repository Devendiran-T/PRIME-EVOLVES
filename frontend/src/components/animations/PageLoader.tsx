import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { useEffect, useState } from "react";
import { CamelMark } from "../common/BrandLogo";

export function PageLoader() {
  const prefersReducedMotion = useReducedMotion();
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    // Non-blocking brief intro only on initial document mount when motion is enabled
    if (prefersReducedMotion) return;
    setVisible(true);
    const timer = window.setTimeout(() => setVisible(false), 550);
    return () => window.clearTimeout(timer);
  }, [prefersReducedMotion]);

  return (
    <AnimatePresence>
      {visible && (
        <motion.div
          initial={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          transition={{ duration: 0.35 }}
          aria-hidden="true"
          className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-obsidian pointer-events-none"
        >
          <CamelMark className="h-14 w-16 drop-shadow-[0_0_24px_rgba(214,169,79,0.5)]" />
          <p className="mt-3 text-sm font-bold tracking-[0.22em] uppercase">
            <span className="text-white">PRIME </span>
            <span className="pe-gold-gradient-text">EVOLVES</span>
          </p>
          <div className="mt-4 h-0.5 w-36 overflow-hidden rounded-full bg-white/10">
            <motion.div
              initial={{ x: "-100%" }}
              animate={{ x: "100%" }}
              transition={{ duration: 0.5, ease: "easeInOut" }}
              className="h-full w-full bg-gradient-to-r from-darkGold via-champagne to-gold"
            />
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
