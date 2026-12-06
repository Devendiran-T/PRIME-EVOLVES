import { Link, Outlet } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { BrandLogo } from "../common/BrandLogo";
import { StatusBadge } from "../common/StatusBadge";

export function AdminShell() {
  return (
    <div className="min-h-screen bg-canvas text-slate-100">
      <header className="flex h-14 items-center justify-between border-b border-borderSubtle bg-surface px-6">
        <div className="flex items-center gap-3">
          <BrandLogo to={ROUTES.ADMIN} />
          <StatusBadge label="ADMIN FOUNDATION" variant="warning" />
        </div>
        <Link
          to={ROUTES.DASHBOARD}
          className="rounded-lg border border-borderSubtle px-3 py-1.5 text-xs font-medium text-slate-300 hover:bg-elevated"
        >
          Back to User App
        </Link>
      </header>
      <main className="mx-auto max-w-7xl p-6">
        <Outlet />
      </main>
    </div>
  );
}
