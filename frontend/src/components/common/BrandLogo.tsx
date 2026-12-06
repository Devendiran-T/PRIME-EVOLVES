import { Link } from "react-router-dom";
import { ROUTES } from "../../constants/routes";

interface BrandLogoProps {
  to?: string;
}

export function CamelMark({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 64 48"
      fill="none"
      aria-hidden="true"
      className={className}
    >
      <defs>
        <linearGradient id="peCamelGold" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stopColor="#F5D68B" />
          <stop offset="55%" stopColor="#D6A94F" />
          <stop offset="100%" stopColor="#9C7028" />
        </linearGradient>
      </defs>
      {/* Stylized golden camel silhouette */}
      <path
        d="M10 38L14 25C15 21 18 19 21 20C24 21 26 14 31 14C35 14 37 20 41 21L47 13C48 11 51 11 53 12L56 14L53 17H49L45 26V39H41V29L35 30V39H31V30L23 29L20 39H16L18 29L13 38H10Z"
        fill="url(#peCamelGold)"
      />
      <path
        d="M6 41H58"
        stroke="url(#peCamelGold)"
        strokeWidth="1.5"
        strokeLinecap="round"
        opacity="0.7"
      />
    </svg>
  );
}

export function BrandLogo({ to = ROUTES.LANDING }: BrandLogoProps) {
  return (
    <Link
      to={to}
      className="group inline-flex items-center gap-2.5 text-white transition-transform duration-300 hover:scale-[1.02]"
    >
      <CamelMark className="h-8 w-9 drop-shadow-[0_0_12px_rgba(214,169,79,0.45)] transition-all duration-300 group-hover:drop-shadow-[0_0_18px_rgba(245,214,139,0.65)]" />
      <span className="text-base font-bold tracking-[0.14em] uppercase">
        <span className="text-white">PRIME </span>
        <span className="pe-gold-gradient-text">EVOLVES</span>
      </span>
    </Link>
  );
}
