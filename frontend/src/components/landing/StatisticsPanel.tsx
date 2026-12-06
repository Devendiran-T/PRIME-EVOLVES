import { Globe, Star, TrendingUp } from "lucide-react";
import { ScrollReveal } from "../animations/ScrollReveal";

const PLATFORM_STATS = [
  {
    icon: TrendingUp,
    value: "1M+",
    label: "Active Traders",
  },
  {
    icon: Globe,
    value: "180+",
    label: "Countries",
  },
  {
    icon: Star,
    value: "99.9%",
    label: "Platform Uptime",
  },
];

export function StatisticsPanel() {
  return (
    <ScrollReveal direction="right" delay={0.12}>
      <div className="rounded-2xl border border-white/10 bg-[#0d0d0f]/95 p-6 shadow-[0_18px_50px_rgba(0,0,0,0.75)] backdrop-blur-md">
        <div className="space-y-5 divide-y divide-white/10">
          {PLATFORM_STATS.map((item, idx) => {
            const Icon = item.icon;
            return (
              <div
                key={item.label}
                className={idx === 0 ? "flex items-center gap-4" : "flex items-center gap-4 pt-5"}
              >
                <Icon className="h-8 w-8 shrink-0 stroke-[1.5] text-gold" />
                <div>
                  <div className="text-2xl font-bold tracking-tight text-white">
                    {item.value}
                  </div>
                  <div className="text-xs font-medium text-zinc-400">
                    {item.label}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </ScrollReveal>
  );
}
