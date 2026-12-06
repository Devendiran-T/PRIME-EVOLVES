import { useQuery } from "@tanstack/react-query";
import {
  ArrowUpRight,
  Bitcoin,
  BarChart3,
  Coins,
  Gem,
  Globe2,
  Layers,
} from "lucide-react";
import { Link } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { marketService } from "../../services/marketService";
import { ScrollReveal } from "../animations/ScrollReveal";

interface FallbackCategory {
  code: string;
  name: string;
  description: string;
  badge: string;
}

const FALLBACK_CATEGORIES: FallbackCategory[] = [
  {
    code: "FOREX",
    name: "Currencies / Forex",
    description:
      "Major, minor, and cross currency pairs routed through dedicated LIVE and OTC pipelines.",
    badge: "LIVE · OTC",
  },
  {
    code: "CRYPTO",
    name: "Cryptocurrencies",
    description:
      "Digital asset pairs tracked with real-time WebSocket candle updates and timestamp provenance.",
    badge: "24/7 FEED",
  },
  {
    code: "COMMODITIES",
    name: "Commodities",
    description:
      "Precious metals and energy benchmarks including gold, silver, and crude spot markets.",
    badge: "SPOT & OTC",
  },
  {
    code: "STOCKS",
    name: "Global Stocks",
    description:
      "Leading equity instruments supported dynamically by configured market data providers.",
    badge: "EQUITIES",
  },
  {
    code: "INDICES",
    name: "Market Indices",
    description:
      "Broad benchmark indices for tracking macro momentum and multi-session volatility.",
    badge: "BENCHMARKS",
  },
];

function getCategoryIcon(code: string) {
  const normalized = code.toUpperCase();
  if (normalized.includes("FOREX") || normalized.includes("CURR")) return Globe2;
  if (normalized.includes("CRYPTO")) return Bitcoin;
  if (normalized.includes("COMM")) return Gem;
  if (normalized.includes("STOCK") || normalized.includes("EQUIT")) return Coins;
  if (normalized.includes("IND")) return BarChart3;
  return Layers;
}

export function MarketsSection() {
  const { data: categories } = useQuery({
    queryKey: ["landing", "categories"],
    queryFn: () => marketService.listCategories(),
    staleTime: 60_000,
    retry: false,
  });

  const displayItems =
    categories && categories.length > 0
      ? categories.map((cat) => {
          const fallback = FALLBACK_CATEGORIES.find(
            (item) => item.code === cat.code.toUpperCase()
          );
          return {
            code: cat.code,
            name: cat.name,
            description:
              fallback?.description ??
              "Multi-market instruments dynamically synchronized from configured data providers.",
            badge: fallback?.badge ?? "LIVE · OTC",
          };
        })
      : FALLBACK_CATEGORIES;

  return (
    <section
      id="markets"
      className="relative bg-[#070708] py-16 lg:py-24"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <ScrollReveal className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
          <div>
            <span className="text-xs font-semibold uppercase tracking-[0.26em] text-gold">
              MULTI-ASSET INFRASTRUCTURE
            </span>
            <h2 className="mt-2.5 text-3xl font-bold tracking-tight text-white sm:text-4xl">
              Global Markets in One Terminal
            </h2>
            <p className="mt-3 max-w-2xl text-sm text-zinc-400 sm:text-base">
              Explore currencies, cryptocurrencies, commodities, equities, and indices with
              strict separation between LIVE exchange feeds and OTC instruments.
            </p>
          </div>
          <Link
            to={ROUTES.TERMINAL}
            className="inline-flex items-center gap-1.5 self-start rounded-full border border-gold/30 bg-gold/10 px-4 py-2 text-xs font-semibold text-champagne transition hover:border-gold hover:bg-gold/20 md:self-auto"
          >
            Open Market Terminal
            <ArrowUpRight className="h-3.5 w-3.5" />
          </Link>
        </ScrollReveal>

        <div className="mt-10 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
          {displayItems.map((item, idx) => {
            const Icon = getCategoryIcon(item.code);
            return (
              <ScrollReveal key={item.code} delay={idx * 0.06}>
                <div className="group flex h-full flex-col justify-between rounded-2xl border border-white/10 bg-obsidianCard/80 p-5 transition duration-300 hover:border-gold/40 hover:bg-[#151412]">
                  <div>
                    <div className="flex items-center justify-between">
                      <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-gold/25 bg-gold/10 text-gold transition group-hover:scale-105">
                        <Icon className="h-5 w-5" />
                      </div>
                      <span className="rounded-full border border-white/10 bg-white/[0.04] px-2.5 py-0.5 text-[10px] font-semibold tracking-wider text-champagne">
                        {item.badge}
                      </span>
                    </div>
                    <h3 className="mt-4 text-base font-semibold text-white">
                      {item.name}
                    </h3>
                    <p className="mt-2 text-xs leading-relaxed text-zinc-400">
                      {item.description}
                    </p>
                  </div>

                  <Link
                    to={ROUTES.TERMINAL}
                    className="mt-5 inline-flex items-center gap-1 text-xs font-semibold text-gold transition group-hover:text-champagne"
                  >
                    Inspect Charts
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </ScrollReveal>
            );
          })}
        </div>
      </div>
    </section>
  );
}
