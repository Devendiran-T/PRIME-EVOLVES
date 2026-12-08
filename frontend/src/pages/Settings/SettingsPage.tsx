import { useEffect, useState } from "react";
import { Card } from "../../components/common/Card";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { LoadingSpinner } from "../../components/common/LoadingSpinner";
import { apiClient, extractApiErrorMessage } from "../../services/apiClient";
import { userService } from "../../services/userService";
import type { UserSettings } from "../../types/auth";

export function SettingsPage() {
  const [settings, setSettings] = useState<UserSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [privacyBusy, setPrivacyBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    userService
      .getSettings()
      .then(setSettings)
      .catch((err) => setError(extractApiErrorMessage(err)))
      .finally(() => setLoading(false));
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!settings) return;
    setError(null);
    setMessage(null);
    setSaving(true);
    try {
      const updated = await userService.updateSettings(settings);
      setSettings(updated);
      setMessage("Preferences saved.");
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading settings..." />;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-white">Account Settings</h1>
        <p className="mt-1 text-sm text-slate-400">
          Configure localization, display currency, and notification alerts.
        </p>
      </div>

      {error && <ErrorBanner message={error} />}
      {message && (
        <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">
          {message}
        </div>
      )}

      {settings && (
        <form onSubmit={handleSave} className="space-y-6">
          <Card title="Preferences">
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <label htmlFor="pref-lang" className="block text-xs font-medium text-slate-300">
                  Preferred Language
                </label>
                <select
                  id="pref-lang"
                  value={settings.language}
                  onChange={(e) => setSettings({ ...settings, language: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                >
                  <option value="en">English</option>
                  <option value="de">Deutsch</option>
                  <option value="es">Español</option>
                </select>
              </div>
              <div>
                <label htmlFor="pref-tz" className="block text-xs font-medium text-slate-300">
                  Timezone
                </label>
                <input
                  id="pref-tz"
                  value={settings.timezone}
                  onChange={(e) => setSettings({ ...settings, timezone: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                />
              </div>
              <div>
                <label htmlFor="pref-ccy" className="block text-xs font-medium text-slate-300">
                  Display Currency
                </label>
                <select
                  id="pref-ccy"
                  value={settings.display_currency}
                  onChange={(e) =>
                    setSettings({ ...settings, display_currency: e.target.value })
                  }
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                >
                  <option value="USD">USD</option>
                  <option value="EUR">EUR</option>
                  <option value="GBP">GBP</option>
                </select>
              </div>
              <div>
                <label htmlFor="pref-theme" className="block text-xs font-medium text-slate-300">
                  Theme
                </label>
                <select
                  id="pref-theme"
                  value={settings.theme}
                  onChange={(e) => setSettings({ ...settings, theme: e.target.value })}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                >
                  <option value="dark">Dark</option>
                </select>
              </div>
            </div>
          </Card>

          <Card title="Notifications">
            <div className="space-y-3 text-xs text-slate-300">
              {(
                [
                  ["email_notifications", "Email notifications"],
                  ["security_alerts", "Security & login alerts"],
                  ["account_updates", "Account & status updates"],
                ] as const
              ).map(([key, label]) => (
                <label key={key} className="flex items-center gap-2.5">
                  <input
                    type="checkbox"
                    checked={Boolean(settings.notification_preferences[key])}
                    onChange={(e) =>
                      setSettings({
                        ...settings,
                        notification_preferences: {
                          ...settings.notification_preferences,
                          [key]: e.target.checked,
                        },
                      })
                    }
                    className="rounded border-borderSubtle bg-canvas"
                  />
                  <span>{label}</span>
                </label>
              ))}
            </div>
          </Card>

          <button
            type="submit"
            disabled={saving}
            className="rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-accentHover disabled:opacity-60"
          >
            {saving ? "Saving..." : "Save Preferences"}
          </button>
        </form>
      )}

      <Card title="Data Privacy & Personal Data Protection">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <p className="text-xs text-slate-400">
            Download an authorized JSON export of your personal account summary or log a formal
            privacy request.
          </p>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={privacyBusy}
              onClick={async () => {
                setPrivacyBusy(true);
                setError(null);
                try {
                  const { data } = await apiClient.get("/users/me/privacy-export");
                  const blob = new Blob([JSON.stringify(data, null, 2)], {
                    type: "application/json",
                  });
                  const url = URL.createObjectURL(blob);
                  const a = document.createElement("a");
                  a.href = url;
                  a.download = "prime-evolves-personal-data-export.json";
                  a.click();
                  URL.revokeObjectURL(url);
                  setMessage("Personal data export downloaded.");
                } catch (err) {
                  setError(extractApiErrorMessage(err));
                } finally {
                  setPrivacyBusy(false);
                }
              }}
              className="rounded-lg border border-borderSubtle bg-canvas px-3 py-1.5 text-xs font-semibold text-slate-200 hover:border-amber-500/40 disabled:opacity-60"
            >
              Export Personal Data (JSON)
            </button>
            <button
              type="button"
              disabled={privacyBusy}
              onClick={async () => {
                setPrivacyBusy(true);
                setError(null);
                try {
                  const { data } = await apiClient.post<{ request_reference: string }>(
                    "/users/me/privacy-request",
                    { request_type: "DATA_EXPORT", notes: "Requested via Settings" }
                  );
                  setMessage(`Privacy request recorded: ${data.request_reference}`);
                } catch (err) {
                  setError(extractApiErrorMessage(err));
                } finally {
                  setPrivacyBusy(false);
                }
              }}
              className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-200 hover:bg-amber-500/20 disabled:opacity-60"
            >
              Submit Privacy Request
            </button>
          </div>
        </div>
      </Card>
    </div>
  );
}
