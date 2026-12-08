import { Compass } from "lucide-react";
import { Link } from "react-router-dom";
import { EmptyState } from "../components/common/EmptyState";
import { ROUTES } from "../constants/routes";

export function NotFoundPage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-obsidian p-6 text-white">
      <div className="w-full max-w-md">
        <EmptyState
          icon={<Compass className="h-5 w-5 text-gold" />}
          title="Page Not Found"
          description="The route you requested does not exist on PRIME EVOLVES."
          action={
            <div className="flex gap-2">
              <Link
                to={ROUTES.DASHBOARD}
                className="rounded-lg border border-gold/35 bg-gold/10 px-4 py-2 text-xs font-semibold text-champagne hover:bg-gold/20"
              >
                Dashboard
              </Link>
              <Link
                to={ROUTES.LANDING}
                className="rounded-lg border border-borderSubtle bg-obsidianPanel px-4 py-2 text-xs font-medium text-white hover:border-gold/35"
              >
                Home
              </Link>
            </div>
          }
        />
      </div>
    </div>
  );
}
