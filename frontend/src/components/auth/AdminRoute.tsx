import { ShieldAlert } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { useAuthStore } from "../../stores/useAuthStore";
import { EmptyState } from "../common/EmptyState";

interface AdminRouteProps {
  children: ReactNode;
}

export function AdminRoute({ children }: AdminRouteProps) {
  const roles = useAuthStore((s) => s.user?.roles ?? []);
  const isAdmin = roles.includes("ADMIN") || roles.includes("SUPER_ADMIN");

  if (!isAdmin) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-obsidian p-6 text-white">
        <div className="w-full max-w-md">
          <EmptyState
            icon={<ShieldAlert className="h-5 w-5 text-[#F05D5E]" />}
            title="Administrative Access Required"
            description="Your account does not hold ADMIN or SUPER_ADMIN permissions. Backend authorization enforces access control on all admin endpoints."
            action={
              <Link
                to={ROUTES.DASHBOARD}
                className="inline-flex rounded-lg border border-gold/35 bg-gold/10 px-4 py-2 text-xs font-semibold text-champagne hover:bg-gold/20"
              >
                Return to Dashboard
              </Link>
            }
          />
        </div>
      </div>
    );
  }

  return <>{children}</>;
}
