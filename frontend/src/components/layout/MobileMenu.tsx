import { Link } from "react-router-dom";
import { ROUTES } from "../../constants/routes";

interface MobileMenuProps {
  open: boolean;
  onClose: () => void;
}

export function MobileMenu({ open, onClose }: MobileMenuProps) {
  if (!open) return null;

  return (
    <div className="border-t border-gold/20 bg-obsidianSecondary px-4 py-4 lg:hidden">
      <nav aria-label="Mobile navigation" className="space-y-2 text-sm">
        <a
          href="#markets"
          onClick={onClose}
          className="block rounded-lg px-3 py-2 text-[#B7B7B7] hover:bg-white/5 hover:text-white"
        >
          Markets
        </a>
        <Link
          to={ROUTES.TERMINAL}
          onClick={onClose}
          className="block rounded-lg px-3 py-2 text-[#B7B7B7] hover:bg-white/5 hover:text-white"
        >
          Trading Terminal
        </Link>
        <a
          href="#platform-features"
          onClick={onClose}
          className="block rounded-lg px-3 py-2 text-[#B7B7B7] hover:bg-white/5 hover:text-white"
        >
          Platforms
        </a>
        <a
          href="#education"
          onClick={onClose}
          className="block rounded-lg px-3 py-2 text-[#B7B7B7] hover:bg-white/5 hover:text-white"
        >
          Education
        </a>
        <div className="flex gap-2 pt-2">
          <Link
            to={ROUTES.LOGIN}
            onClick={onClose}
            className="flex-1 rounded-full border border-gold/35 py-2 text-center text-xs font-medium text-white"
          >
            Login
          </Link>
          <Link
            to={ROUTES.REGISTER}
            onClick={onClose}
            className="pe-gold-button flex-1 rounded-full py-2 text-center text-xs font-semibold"
          >
            Get Started
          </Link>
        </div>
      </nav>
    </div>
  );
}
