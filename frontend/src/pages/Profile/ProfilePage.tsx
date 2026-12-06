import { useEffect, useState } from "react";
import { Card } from "../../components/common/Card";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { LoadingSpinner } from "../../components/common/LoadingSpinner";
import { StatusBadge } from "../../components/common/StatusBadge";
import { extractApiErrorMessage } from "../../services/apiClient";
import { userService } from "../../services/userService";
import { useAuthStore } from "../../stores/useAuthStore";
import type { UserProfile } from "../../types/auth";

export function ProfilePage() {
  const { user, setUser } = useAuthStore();
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [phone, setPhone] = useState(user?.phone ?? "");
  const [country, setCountry] = useState(user?.country ?? "");
  const [displayName, setDisplayName] = useState("");
  const [avatarUrl, setAvatarUrl] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([userService.getMe(), userService.getProfile()])
      .then(([me, prof]) => {
        if (!active) return;
        setUser(me);
        setFullName(me.full_name);
        setPhone(me.phone ?? "");
        setCountry(me.country ?? "");
        setProfile(prof);
        setDisplayName(prof.display_name ?? "");
        setAvatarUrl(prof.avatar_url ?? "");
      })
      .catch((err) => {
        if (active) setError(extractApiErrorMessage(err));
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [setUser]);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setSaving(true);
    try {
      const [updatedUser, updatedProf] = await Promise.all([
        userService.updateMe({ full_name: fullName, phone, country }),
        userService.updateProfile({
          display_name: displayName || null,
          avatar_url: avatarUrl || null,
        }),
      ]);
      setUser(updatedUser);
      setProfile(updatedProf);
      setMessage("Profile updated successfully.");
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading profile..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-white">User Profile</h1>
        <p className="mt-1 text-sm text-slate-400">
          Manage your personal details and view verification status.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}
      {message && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">
          {message}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <Card title="Identity Summary">
          {user && (
            <dl className="space-y-2.5 text-xs">
              <div className="flex justify-between">
                <dt className="text-slate-400">User ID</dt>
                <dd className="font-mono text-slate-200">#{user.id}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-400">Email</dt>
                <dd className="text-slate-200">{user.email}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-400">Email Verified</dt>
                <dd>
                  <StatusBadge
                    label={user.email_verified ? "VERIFIED" : "UNVERIFIED"}
                    variant={user.email_verified ? "success" : "warning"}
                  />
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-400">Account Status</dt>
                <dd>
                  <StatusBadge
                    label={user.status}
                    variant={user.status === "ACTIVE" ? "success" : "warning"}
                  />
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="text-slate-400">Registered</dt>
                <dd className="text-slate-300">
                  {new Date(user.created_at).toLocaleDateString()}
                </dd>
              </div>
            </dl>
          )}
        </Card>

        <Card title="Edit Personal Information" className="lg:col-span-2">
          <form onSubmit={handleSave} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="prof-full-name" className="block text-xs font-medium text-slate-300">
                  Full Name
                </label>
                <input
                  id="prof-full-name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                />
              </div>
              <div>
                <label htmlFor="prof-display-name" className="block text-xs font-medium text-slate-300">
                  Display Name
                </label>
                <input
                  id="prof-display-name"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                />
              </div>
              <div>
                <label htmlFor="prof-phone" className="block text-xs font-medium text-slate-300">
                  Phone Number
                </label>
                <input
                  id="prof-phone"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                />
              </div>
              <div>
                <label htmlFor="prof-country" className="block text-xs font-medium text-slate-300">
                  Country
                </label>
                <input
                  id="prof-country"
                  value={country}
                  onChange={(e) => setCountry(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                />
              </div>
            </div>
            <div>
              <label htmlFor="prof-avatar" className="block text-xs font-medium text-slate-300">
                Profile Image URL ({profile?.preferred_language ?? "en"})
              </label>
              <input
                id="prof-avatar"
                value={avatarUrl}
                onChange={(e) => setAvatarUrl(e.target.value)}
                placeholder="https://..."
                className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
              />
            </div>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-accentHover disabled:opacity-60"
            >
              {saving ? "Saving..." : "Save Profile"}
            </button>
          </form>
        </Card>
      </div>
    </div>
  );
}
