import { Headphones, ShieldCheck, TrendingUp, Zap } from "lucide-react";
import { ScrollReveal } from "../animations/ScrollReveal";

const ADVANTAGES = [
  {
    icon: ShieldCheck,
    title: "Ultra-Secure Trading Environment",
    description: "Your security, our priority.",
  },
  {
    icon: Zap,
    title: "Lightning-Fast Execution",
    description: "Trade at the speed of markets.",
  },
  {
    icon: TrendingUp,
    title: "Advanced Analytics",
    description: "Make data-driven decisions.",
  },
  {
    icon: Headphones,
    title: "24/7 Global Support",
    description: "We're here, always.",
  },
];

export function FeatureHighlights() {
  return (
    <section id="advantages" className="mx-auto max-w-[1400px] px-4 py-8 sm:px-6 lg:px-10">
      <ScrollReveal>
        <div className="rounded-2xl border border-white/10 bg-[#0c0c0e]/90 shadow-[0_16px_48px_rgba(0,0,0,0.65)] backdrop-blur-md">
          <div className="grid divide-y divide-white/10 md:grid-cols-4 md:divide-x md:divide-y-0">
            {ADVANTAGES.map(({ icon: Icon, title, description }) => (
              <div
                key={title}
                className="group relative flex items-center gap-4 px-6 py-5 transition-colors duration-300 hover:bg-white/[0.02]"
              >
                <Icon className="h-8 w-8 shrink-0 stroke-[1.5] text-gold transition-transform duration-300 group-hover:scale-105 group-hover:text-champagne" />
                <div>
                  <h2 className="text-sm font-semibold leading-snug text-white">
                    {title}
                  </h2>
                  <p className="mt-1 text-xs text-zinc-400">{description}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </ScrollReveal>
    </section>
  );
}
