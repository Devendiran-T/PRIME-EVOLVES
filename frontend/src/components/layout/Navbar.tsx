import { ArrowRight, ChevronDown, Globe, Menu, X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { useAuthStore } from "../../stores/useAuthStore";
import { BrandLogo } from "../common/BrandLogo";
import { MobileMenu } from "./MobileMenu";

interface NavDropdownItem {
  label: string;
  href: string;
  isRoute?: boolean;
}

interface NavGroup {
  id: string;
  label: string;
  items: NavDropdownItem[];
}

const NAV_GROUPS: NavGroup[] = [
  {
    id: "markets",
    label: "Markets",
    items: [
      { label: "Currencies / Forex", href: "#markets" },
      { label: "Cryptocurrencies", href: "#markets" },
      { label: "Commodities & Gold", href: "#markets" },
      { label: "Global Stocks & Indices", href: "#markets" },
    ],
  },
  {
    id: "trading",
    label: "Trading",
    items: [
      { label: "Trading Terminal", href: ROUTES.TERMINAL, isRoute: true },
      { label: "Open Demo Account", href: ROUTES.REGISTER, isRoute: true },
      { label: "Trading Advantages", href: "#advantages" },
    ],
  },
  {
    id: "platforms",
    label: "Platforms",
    items: [
      { label: "Web Trading Workspace", href: "#trading-potential" },
      { label: "Charting & Indicators", href: "#platform-features" },
      { label: "Dashboard Overview", href: ROUTES.DASHBOARD, isRoute: true },
    ],
  },
  {
    id: "education",
    label: "Education",
    items: [
      { label: "Trading Basics", href: "#education" },
      { label: "Technical Analysis", href: "#education" },
      { label: "Risk Management", href: "#education" },
    ],
  },
  {
    id: "about",
    label: "About",
    items: [
      { label: "Platform Architecture", href: "#platform-features" },
      { label: "Security & Compliance", href: "#advantages" },
    ],
  },
];

export function Navbar() {
  const user = useAuthStore((s) => s.user);
  const [scrolled, setScrolled] = useState(false);
  const [openMenu, setOpenMenu] = useState<string | null>(null);
  const [langOpen, setLangOpen] = useState(false);
  const [language, setLanguage] = useState("EN");
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  return (
    <header
      className={`sticky top-0 z-40 border-b transition-colors duration-300 ${
        scrolled
          ? "border-gold/25 bg-obsidian/95 backdrop-blur-md"
          : "border-white/5 bg-obsidian/70 backdrop-blur-sm"
      }`}
    >
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <BrandLogo />

        {/* Center Navigation with working dropdowns */}
        <nav
          aria-label="Primary navigation"
          className="hidden items-center gap-6 lg:flex"
        >
          {NAV_GROUPS.map((group) => (
            <div
              key={group.id}
              className="relative"
              onMouseLeave={() => setOpenMenu(null)}
            >
              <button
                type="button"
                aria-expanded={openMenu === group.id}
                onClick={() =>
                  setOpenMenu(openMenu === group.id ? null : group.id)
                }
                onMouseEnter={() => setOpenMenu(group.id)}
                className="group inline-flex items-center gap-1 py-2 text-xs font-medium tracking-wide text-[#B7B7B7] transition-colors hover:text-white"
              >
                <span className="relative">
                  {group.label}
                  <span className="absolute -bottom-1 left-0 h-[1.5px] w-0 bg-gold transition-all duration-300 group-hover:w-full" />
                </span>
                <ChevronDown className="h-3.5 w-3.5 text-gold/70 transition-transform duration-200" />
              </button>

              {openMenu === group.id && (
                <div className="absolute left-0 top-full z-30 w-56 rounded-xl border border-gold/25 bg-obsidianCard/95 p-1.5 shadow-2xl backdrop-blur-md">
                  {group.items.map((item) =>
                    item.isRoute ? (
                      <Link
                        key={item.label}
                        to={item.href}
                        onClick={() => setOpenMenu(null)}
                        className="block rounded-lg px-3 py-2 text-xs text-[#B7B7B7] transition-colors hover:bg-white/5 hover:text-champagne"
                      >
                        {item.label}
                      </Link>
                    ) : (
                      <a
                        key={item.label}
                        href={item.href}
                        onClick={() => setOpenMenu(null)}
                        className="block rounded-lg px-3 py-2 text-xs text-[#B7B7B7] transition-colors hover:bg-white/5 hover:text-champagne"
                      >
                        {item.label}
                      </a>
                    )
                  )}
                </div>
              )}
            </div>
          ))}
        </nav>

        {/* Right Controls */}
        <div className="flex items-center gap-3">
          {/* Language Selector */}
          <div className="relative hidden sm:block">
            <button
              type="button"
              aria-label="Select language"
              onClick={() => setLangOpen((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-full border border-white/10 px-2.5 py-1.5 text-xs text-[#B7B7B7] transition-colors hover:border-gold/40 hover:text-white"
            >
              <Globe className="h-3.5 w-3.5 text-gold" />
              <span>{language}</span>
              <ChevronDown className="h-3 w-3" />
            </button>
            {langOpen && (
              <div className="absolute right-0 mt-2 w-24 rounded-lg border border-gold/25 bg-obsidianCard p-1 text-xs shadow-xl">
                {["EN", "DE", "ES"].map((code) => (
                  <button
                    key={code}
                    type="button"
                    onClick={() => {
                      setLanguage(code);
                      setLangOpen(false);
                    }}
                    className={`block w-full rounded px-2.5 py-1.5 text-left ${
                      language === code
                        ? "bg-gold/15 text-champagne"
                        : "text-[#B7B7B7] hover:bg-white/5"
                    }`}
                  >
                    {code}
                  </button>
                ))}
              </div>
            )}
          </div>

          {user ? (
            <Link
              to={ROUTES.DASHBOARD}
              className="pe-gold-button pe-btn-shine inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-semibold"
            >
              <span>Dashboard</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </Link>
          ) : (
            <>
              <Link
                to={ROUTES.LOGIN}
                className="hidden rounded-full border border-gold/35 px-4 py-1.5 text-xs font-medium text-white transition-colors hover:border-champagne hover:bg-white/5 sm:inline-flex"
              >
                Login
              </Link>
              <Link
                to={ROUTES.REGISTER}
                className="pe-gold-button pe-btn-shine inline-flex items-center gap-1.5 rounded-full px-4 py-1.5 text-xs font-semibold transition-all"
              >
                <span>Get Started</span>
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </>
          )}

          <button
            type="button"
            aria-label={mobileOpen ? "Close menu" : "Open menu"}
            onClick={() => setMobileOpen((v) => !v)}
            className="rounded-lg border border-gold/25 p-1.5 text-slate-200 hover:bg-white/5 lg:hidden"
          >
            {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
          </button>
        </div>
      </div>

      <MobileMenu open={mobileOpen} onClose={() => setMobileOpen(false)} />
    </header>
  );
}
