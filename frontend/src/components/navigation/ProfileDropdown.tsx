import {
  ChevronDown,
  LockKeyhole,
  LogOut,
  Settings,
  ShieldCheck,
  UserCircle,
  Wallet,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { authService } from "../../services/authService";
import { useAuthStore } from "../../stores/useAuthStore";

export function ProfileDropdown() {
  const navigate = useNavigate();
  const { user, activeAccount, clearAuth } = useAuthStore();
  const [open, setOpen] = useState(false);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    document.addEventListener("mousedown", handleClickOutside);
    window.addEventListener("keydown", handleEscape);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
      window.removeEventListener("keydown", handleEscape);
    };
  }, [open]);

  const handleLogout = async () => {
    setOpen(false);
    try {
      await authService.logout();
    } finally {
      clearAuth();
      navigate(ROUTES.LOGIN);
    }
  };

  return (
    <div ref={containerRef} className="relative">
      <button
        type="button"
        aria-label="User profile menu"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className="inline-flex items-center gap-2 rounded-lg border border-borderSubtle bg-obsidianPanel px-2.5 py-1.5 text-xs font-medium text-white transition hover:border-gold/45 hover:bg-obsidianCard"
      >
        <UserCircle className="h-4 w-4 text-gold" />
        <span className="hidden max-w-[110px] truncate md:inline">
          {user?.full_name ?? "Trader"}
        </span>
        <ChevronDown
          className={`h-3.5 w-3.5 text-textSecondary transition-transform duration-150 ${
            open ? "rotate-180" : ""
          }`}
        />
      </button>

      {open && (
        <div
          role="menu"
          className="absolute right-0 z-50 mt-2 w-60 overflow-hidden rounded-xl border border-gold/25 bg-obsidianPanel py-1.5 text-xs shadow-2xl"
        >
          <div className="border-b border-borderSubtle px-3.5 py-2.5">
            <p className="truncate font-semibold text-white">
              {user?.full_name ?? "Account"}
            </p>
            <p className="truncate text-[11px] text-textSecondary">
              {user?.email ?? ""}
            </p>
            {activeAccount && (
              <p className="mt-1 font-mono text-[11px] text-champagne">
                {activeAccount.account_type} ·{" "}
                {Number(activeAccount.balance).toLocaleString(undefined, {
                  minimumFractionDigits: 2,
                  maximumFractionDigits: 2,
                })}{" "}
                {activeAccount.currency}
              </p>
            )}
          </div>

          <div className="py-1">
            <Link
              to={ROUTES.PROFILE}
              onClick={() => setOpen(false)}
              className="flex items-center gap-2.5 px-3.5 py-2 text-zinc-300 hover:bg-obsidianCard hover:text-white"
            >
              <UserCircle className="h-3.5 w-3.5 text-gold" />
              <span>Profile</span>
            </Link>
            <Link
              to={ROUTES.VERIFICATION}
              onClick={() => setOpen(false)}
              className="flex items-center gap-2.5 px-3.5 py-2 text-zinc-300 hover:bg-obsidianCard hover:text-white"
            >
              <ShieldCheck className="h-3.5 w-3.5 text-gold" />
              <span>KYC Verification</span>
            </Link>
            <Link
              to={ROUTES.WALLET}
              onClick={() => setOpen(false)}
              className="flex items-center gap-2.5 px-3.5 py-2 text-zinc-300 hover:bg-obsidianCard hover:text-white"
            >
              <Wallet className="h-3.5 w-3.5 text-gold" />
              <span>Wallet</span>
            </Link>
            <Link
              to={ROUTES.SECURITY}
              onClick={() => setOpen(false)}
              className="flex items-center gap-2.5 px-3.5 py-2 text-zinc-300 hover:bg-obsidianCard hover:text-white"
            >
              <LockKeyhole className="h-3.5 w-3.5 text-gold" />
              <span>Security</span>
            </Link>
            <Link
              to={ROUTES.SETTINGS}
              onClick={() => setOpen(false)}
              className="flex items-center gap-2.5 px-3.5 py-2 text-zinc-300 hover:bg-obsidianCard hover:text-white"
            >
              <Settings className="h-3.5 w-3.5 text-gold" />
              <span>Settings</span>
            </Link>
          </div>

          <div className="border-t border-borderSubtle pt-1">
            <button
              type="button"
              onClick={handleLogout}
              className="flex w-full items-center gap-2.5 px-3.5 py-2 text-left text-[#F05D5E] hover:bg-obsidianCard"
            >
              <LogOut className="h-3.5 w-3.5" />
              <span>Logout</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
