import { useEffect, useState } from "react";
import { Card } from "../../components/common/Card";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { StatusBadge } from "../../components/common/StatusBadge";
import { extractApiErrorMessage } from "../../services/apiClient";
import { authService } from "../../services/authService";
import { useAuthStore } from "../../stores/useAuthStore";
import type { SessionInfo } from "../../types/auth";

export function SecurityPage() {
  const { user, clearAuth } = useAuthStore();
  const [sessions, setSessions] = useState<SessionInfo[]>([]);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadSessions = async () => {
    try {
      setSessions(await authService.listSessions());
    } catch (err) {
      setError(extractApiErrorMessage(err));
    }
  };

  useEffect(() => {
    loadSessions();
  }, []);

  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    try {
      const res = await authService.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
        confirm_password: confirmPassword,
      });
      setMessage(res.message);
      setCurrentPassword("");
      setNewPassword("");
      setConfirmPassword("");
      await loadSessions();
    } catch (err) {
      setError(extractApiErrorMessage(err));
    }
  };

  const handleRevokeSession = async (id: number) => {
    try {
      await authService.revokeSession(id);
      await loadSessions();
    } catch (err) {
      setError(extractApiErrorMessage(err));
    }
  };

  const handleLogoutAll = async () => {
    try {
      await authService.logoutAll();
      clearAuth();
    } catch (err) {
      setError(extractApiErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-white">Security Settings</h1>
        <p className="mt-1 text-sm text-slate-400">
          Manage your password and active authenticated sessions.
          {user?.last_login_at && (
            <span className="ml-2 text-slate-500">
              Last login: {new Date(user.last_login_at).toLocaleString()}
            </span>
          )}
        </p>
      </div>

      {error && <ErrorBanner message={error} />}
      {message && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">
          {message}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Change Password">
          <form onSubmit={handleChangePassword} className="space-y-3">
            <input
              type="password"
              placeholder="Current password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              required
              className="w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
            />
            <input
              type="password"
              placeholder="New password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              required
              className="w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
            />
            <input
              type="password"
              placeholder="Confirm new password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              required
              className="w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
            />
            <button
              type="submit"
              className="rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-accentHover"
            >
              Update Password
            </button>
          </form>
        </Card>

        <Card
          title="Active Sessions"
          actions={
            <button
              type="button"
              onClick={handleLogoutAll}
              className="rounded-lg border border-rose-500/40 px-3 py-1 text-xs font-medium text-rose-300 hover:bg-rose-500/10"
            >
              Logout All Sessions
            </button>
          }
        >
          <div className="space-y-2.5 text-xs">
            {sessions.length === 0 && (
              <p className="text-slate-400">No active sessions found.</p>
            )}
            {sessions.map((s) => (
              <div
                key={s.id}
                className="flex items-center justify-between rounded-lg border border-borderSubtle bg-canvas p-3"
              >
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-medium text-slate-200">
                      {s.ip_address ?? "Unknown IP"}
                    </span>
                    {s.is_current && <StatusBadge label="CURRENT" variant="success" />}
                  </div>
                  <p className="mt-0.5 truncate text-slate-500">
                    Expires {new Date(s.expires_at).toLocaleDateString()}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => handleRevokeSession(s.id)}
                  className="rounded border border-borderSubtle px-2.5 py-1 text-slate-300 hover:bg-elevated"
                >
                  Revoke
                </button>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
}
