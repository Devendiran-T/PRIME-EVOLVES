import { motion, useReducedMotion } from "framer-motion";
import camelHeroImg from "../../assets/camel-hero.jpg";

export function CamelArtwork() {
  const prefersReducedMotion = useReducedMotion();

  return (
    <motion.div
      initial={prefersReducedMotion ? false : { opacity: 0, x: -24 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.9, delay: 0.1, ease: [0.22, 1, 0.36, 1] }}
      className="relative select-none"
    >
      {/* Golden ambient rim glow behind camel & crescent */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -left-8 top-4 h-72 w-72 rounded-full bg-gold/20 blur-[95px]"
      />
      <div className="relative overflow-hidden">
        <img
          src={camelHeroImg}
          alt="PRIME EVOLVES golden camel emblem overlooking a golden city skyline"
          className="h-auto w-full scale-[1.14] object-cover opacity-95 [mask-image:radial-gradient(ellipse_78%_76%_at_48%_52%,#000_46%,transparent_88%)]"
        />
      </div>
    </motion.div>
  );
}
