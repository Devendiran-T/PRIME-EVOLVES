import { LogOut, Menu } from "lucide-react";
import { useNavigate } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { useHealth } from "../../hooks/useHealth";
import { authService } from "../../services/authService";
import { useAppStore } from "../../stores/useAppStore";
import { useAuthStore } from "../../stores/useAuthStore";
import { AccountModeSelector } from "../accounts/AccountModeSelector";
import { StatusBadge } from "../common/StatusBadge";

export function TopBar() {
  const navigate = useNavigate();
  const { sidebarOpen, setSidebarOpen } = useAppStore();
  const { user, clearAuth } = useAuthStore();
  const { data: health, isError } = useHealth();

  const handleLogout = async () => {
    try {
      await authService.logout();
    } finally {
      clearAuth();
      navigate(ROUTES.LOGIN);
    }
  };

  return (
    <header className="flex h-14 items-center justify-between border-b border-borderSubtle bg-surface px-4 lg:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={() => setSidebarOpen(!sidebarOpen)}
          aria-label="Toggle navigation"
          className="rounded-lg border border-borderSubtle p-1.5 text-slate-400 hover:bg-elevated hover:text-slate-100 lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>
        <AccountModeSelector />
      </div>

      <div className="flex items-center gap-3">
        <StatusBadge
          label={
            isError
              ? "API OFFLINE"
              : health
              ? `API ${health.status.toUpperCase()}`
              : "API CHECKING"
          }
          variant={
            isError
              ? "danger"
              : health?.status === "healthy"
              ? "success"
              : "warning"
          }
        />
        {user && (
          <button
            type="button"
            onClick={handleLogout}
            className="inline-flex items-center gap-1.5 rounded-lg border border-borderSubtle px-2.5 py-1 text-xs font-medium text-slate-300 hover:bg-elevated"
          >
            <LogOut className="h-3.5 w-3.5" />
            <span>Logout</span>
          </button>
        )}
      </div>
    </header>
  );
}
