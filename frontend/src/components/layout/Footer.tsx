import { ArrowUp } from "lucide-react";
import { Link } from "react-router-dom";
import { BRAND_CONFIG } from "../../constants/brand";
import { ROUTES } from "../../constants/routes";
import { BrandLogo } from "../common/BrandLogo";

export function Footer() {
  return (
    <footer className="border-t border-gold/15 bg-obsidianSecondary py-14">
      <div className="mx-auto max-w-7xl px-4 sm:px-6">
        <div className="grid gap-10 border-b border-white/10 pb-12 sm:grid-cols-2 lg:grid-cols-5">
          <div className="space-y-4 lg:col-span-2">
            <BrandLogo />
            <p className="max-w-xs text-xs leading-relaxed text-[#B7B7B7]">
              {BRAND_CONFIG.tagline} — {BRAND_CONFIG.headline} Simulated demo
              trading environment active; real-money execution remains disabled
              until regulatory authorization.
            </p>
          </div>

          <div className="space-y-2.5 text-xs">
            <p className="font-semibold uppercase tracking-wider text-champagne">
              Markets &amp; Trading
            </p>
            <a href="#markets" className="block text-[#B7B7B7] hover:text-white">
              Multi-Market Catalog
            </a>
            <Link
              to={ROUTES.TERMINAL}
              className="block text-[#B7B7B7] hover:text-white"
            >
              Trading Terminal
            </Link>
            <a
              href="#platform-features"
              className="block text-[#B7B7B7] hover:text-white"
            >
              Technical Analysis
            </a>
          </div>

          <div className="space-y-2.5 text-xs">
            <p className="font-semibold uppercase tracking-wider text-champagne">
              Education &amp; Support
            </p>
            <a
              href="#education"
              className="block text-[#B7B7B7] hover:text-white"
            >
              Market Education
            </a>
            <Link
              to={ROUTES.REGISTER}
              className="block text-[#B7B7B7] hover:text-white"
            >
              Open Demo Account
            </Link>
            <span className="block text-[#B7B7B7]">
              {BRAND_CONFIG.supportEmail}
            </span>
          </div>

          <div className="space-y-2.5 text-xs">
            <p className="font-semibold uppercase tracking-wider text-champagne">
              Legal &amp; Risk
            </p>
            <span className="block text-[#B7B7B7]">Privacy Policy</span>
            <span className="block text-[#B7B7B7]">Terms &amp; Conditions</span>
            <span className="block text-slate-400">
              Risk Disclosure: Trading involves market risk. Demo accounts use
              virtual funds only.
            </span>
          </div>
        </div>

        <div className="mt-6 flex flex-wrap items-center justify-between gap-4 text-xs text-slate-500">
          <p>
            © {new Date().getFullYear()} {BRAND_CONFIG.name}. All rights
            reserved.
          </p>
          <button
            type="button"
            onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })}
            className="inline-flex items-center gap-1.5 text-xs font-medium text-champagne hover:text-white"
          >
            <span>Back to Top</span>
            <ArrowUp className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>
    </footer>
  );
}
