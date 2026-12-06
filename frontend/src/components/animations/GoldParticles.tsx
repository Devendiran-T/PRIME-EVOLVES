import { useReducedMotion } from "framer-motion";

const PARTICLES = [
  { left: "12%", top: "24%", size: 3, opacity: 0.45 },
  { left: "26%", top: "68%", size: 2, opacity: 0.3 },
  { left: "44%", top: "18%", size: 2.5, opacity: 0.35 },
  { left: "63%", top: "74%", size: 3, opacity: 0.4 },
  { left: "78%", top: "28%", size: 2, opacity: 0.35 },
  { left: "89%", top: "58%", size: 2.5, opacity: 0.3 },
];

export function GoldParticles() {
  const prefersReducedMotion = useReducedMotion();
  if (prefersReducedMotion) return null;

  return (
    <div
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 overflow-hidden"
    >
      {PARTICLES.map((p, idx) => (
        <span
          key={idx}
          style={{
            left: p.left,
            top: p.top,
            width: `${p.size}px`,
            height: `${p.size}px`,
            opacity: p.opacity,
          }}
          className="absolute rounded-full bg-champagne shadow-[0_0_8px_rgba(245,214,139,0.75)] animate-pulse"
        />
      ))}
    </div>
  );
}
