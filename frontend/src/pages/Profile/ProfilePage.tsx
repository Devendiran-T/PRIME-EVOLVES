import { Camera, CheckCircle2, ShieldCheck, Trash2, Upload } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Card } from "../../components/common/Card";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { LoadingSpinner } from "../../components/common/LoadingSpinner";
import { PageHeader } from "../../components/common/PageHeader";
import { PrimaryButton } from "../../components/common/PrimaryButton";
import { SecondaryButton } from "../../components/common/SecondaryButton";
import { StatusBadge } from "../../components/common/StatusBadge";
import { COUNTRY_OPTIONS } from "../../constants/countries";
import { ROUTES } from "../../constants/routes";
import { extractApiErrorMessage } from "../../services/apiClient";
import { kycService } from "../../services/kycService";
import { userService } from "../../services/userService";
import { useAuthStore } from "../../stores/useAuthStore";
import { useToastStore } from "../../stores/useToastStore";
import type { UserProfile } from "../../types/auth";

function getInitials(name: string | undefined): string {
  const parts = (name ?? "PE").trim().split(/\s+/);
  if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
  return `${parts[0][0] ?? ""}${parts[parts.length - 1][0] ?? ""}`.toUpperCase();
}

function getKycBadgeVariant(status: string | undefined) {
  switch (status) {
    case "APPROVED":
      return "success";
    case "PENDING_REVIEW":
    case "UNDER_REVIEW":
      return "gold";
    case "REJECTED":
    case "EXPIRED":
      return "danger";
    case "RESUBMISSION_REQUIRED":
    case "INCOMPLETE":
      return "warning";
    default:
      return "neutral";
  }
}

export function ProfilePage() {
  const { user, activeAccount, setUser } = useAuthStore();
  const pushToast = useToastStore((s) => s.pushToast);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [fullName, setFullName] = useState(user?.full_name ?? "");
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [phone, setPhone] = useState(user?.phone ?? "");
  const [country, setCountry] = useState(user?.country ?? "United Kingdom");
  const [nationality, setNationality] = useState("");
  const [stateProvince, setStateProvince] = useState("");
  const [city, setCity] = useState("");
  const [postalCode, setPostalCode] = useState("");
  const [residentialAddress, setResidentialAddress] = useState("");

  const [photoSrc, setPhotoSrc] = useState<string | null>(null);
  const [pendingPhotoFile, setPendingPhotoFile] = useState<File | null>(null);
  const [pendingPhotoPreview, setPendingPhotoPreview] = useState<string | null>(null);
  const [photoBusy, setPhotoBusy] = useState(false);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([userService.getMe(), userService.getProfile()])
      .then(async ([me, prof]) => {
        if (!active) return;
        setUser(me);
        setFullName(me.full_name);
        setPhone(me.phone ?? "");
        setCountry(me.country ?? "United Kingdom");
        setProfile(prof);
        setFirstName(prof.first_name ?? "");
        setLastName(prof.last_name ?? "");
        setDisplayName(prof.display_name ?? "");
        setDateOfBirth(prof.date_of_birth ?? "");
        setNationality(prof.nationality ?? "");
        setStateProvince(prof.state ?? "");
        setCity(prof.city ?? "");
        setPostalCode(prof.postal_code ?? "");
        setResidentialAddress(prof.residential_address ?? "");

        if (prof.profile_photo_reference && typeof URL.createObjectURL === "function") {
          try {
            const blob = await kycService.fetchProfilePhotoBlob();
            if (active) setPhotoSrc(URL.createObjectURL(blob));
          } catch {
            // ignore missing photo blob in mocked/test contexts
          }
        }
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

  const handlePhotoFileSelect = (file: File | undefined) => {
    if (!file) return;
    setError(null);
    if (!["image/jpeg", "image/jpg", "image/png"].includes(file.type)) {
      setError("Profile photo must be JPG or PNG.");
      return;
    }
    if (file.size > 2 * 1024 * 1024) {
      setError("Profile photo must be 2 MB or smaller.");
      return;
    }
    setPendingPhotoFile(file);
    if (typeof URL.createObjectURL === "function") {
      setPendingPhotoPreview(URL.createObjectURL(file));
    }
  };

  const handleSavePhoto = async () => {
    if (!pendingPhotoFile) return;
    setPhotoBusy(true);
    setError(null);
    try {
      const updated = await kycService.uploadProfilePhoto(pendingPhotoFile);
      setUser(updated.user);
      setProfile(updated.profile);
      setPhotoSrc(pendingPhotoPreview);
      setPendingPhotoFile(null);
      setPendingPhotoPreview(null);
      pushToast({
        title: "Profile photo updated",
        message: "Photo encrypted and saved privately.",
        tone: "success",
      });
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setPhotoBusy(false);
    }
  };

  const handleRemovePhoto = async () => {
    setPhotoBusy(true);
    setError(null);
    try {
      const updated = await kycService.removeProfilePhoto();
      setUser(updated.user);
      setProfile(updated.profile);
      setPhotoSrc(null);
      setPendingPhotoFile(null);
      setPendingPhotoPreview(null);
      pushToast({
        title: "Profile photo removed",
        tone: "info",
      });
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setPhotoBusy(false);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setMessage(null);
    if (dateOfBirth && new Date(dateOfBirth) >= new Date()) {
      setError("Date of birth must be in the past.");
      return;
    }

    setSaving(true);
    try {
      const [updatedUser, updatedProf] = await Promise.all([
        userService.updateMe({ full_name: fullName, phone, country }),
        userService.updateProfile({
          first_name: firstName || null,
          last_name: lastName || null,
          display_name: displayName || null,
          date_of_birth: dateOfBirth || null,
          nationality: nationality || null,
          state: stateProvince || null,
          city: city || null,
          postal_code: postalCode || null,
          residential_address: residentialAddress || null,
        }),
      ]);
      setUser(updatedUser);
      setProfile(updatedProf);
      setMessage("Profile updated successfully.");
      pushToast({
        title: "Profile saved",
        message: "Personal and contact information updated.",
        tone: "success",
      });
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  if (loading) return <LoadingSpinner label="Loading profile..." />;

  const activePhotoUrl = pendingPhotoPreview ?? photoSrc;
  const kycStatus = user?.kyc_status ?? "NOT_STARTED";

  return (
    <div className="space-y-6">
      <PageHeader
        title="User Profile"
        subtitle="Manage your personal details, profile photo, contact verification, and KYC status."
        badge={
          <StatusBadge
            label={`KYC: ${kycStatus.replace(/_/g, " ")}`}
            variant={getKycBadgeVariant(kycStatus)}
          />
        }
        actions={
          <Link
            to={ROUTES.VERIFICATION}
            className="pe-gold-button inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-xs font-semibold"
          >
            <ShieldCheck className="h-3.5 w-3.5" />
            <span>Verification Center</span>
          </Link>
        }
      />

      {error && <ErrorBanner message={error} />}
      {message && (
        <div className="flex items-center gap-2 rounded-xl border border-[#20C997]/35 bg-[#20C997]/10 p-3 text-xs text-[#20C997]">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{message}</span>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left Column: Photo & Account Overview */}
        <div className="space-y-6 lg:col-span-4">
          <Card title="Profile Photo" subtitle="Private encrypted storage (JPG or PNG, max 2 MB)">
            <div className="flex flex-col items-center gap-4 text-center">
              {activePhotoUrl ? (
                <img
                  src={activePhotoUrl}
                  alt={user?.full_name ?? "Profile avatar"}
                  className="h-24 w-24 rounded-full border-2 border-gold/50 object-cover shadow-lg"
                />
              ) : (
                <div className="flex h-24 w-24 items-center justify-center rounded-full border-2 border-gold/40 bg-gradient-to-br from-gold/25 to-obsidianPanel font-mono text-2xl font-bold text-champagne">
                  {getInitials(user?.full_name)}
                </div>
              )}

              <input
                ref={fileInputRef}
                type="file"
                accept=".jpg,.jpeg,.png"
                aria-label="Upload profile photo"
                onChange={(e) => handlePhotoFileSelect(e.target.files?.[0])}
                className="hidden"
              />

              <div className="flex flex-wrap justify-center gap-2">
                <SecondaryButton
                  onClick={() => fileInputRef.current?.click()}
                  disabled={photoBusy}
                  icon={<Camera className="h-3.5 w-3.5 text-gold" />}
                >
                  {activePhotoUrl ? "Change Photo" : "Upload Photo"}
                </SecondaryButton>

                {pendingPhotoFile && (
                  <PrimaryButton
                    onClick={handleSavePhoto}
                    loading={photoBusy}
                    icon={<Upload className="h-3.5 w-3.5" />}
                  >
                    Save Photo
                  </PrimaryButton>
                )}

                {(photoSrc || profile?.profile_photo_reference) && !pendingPhotoFile && (
                  <SecondaryButton
                    onClick={handleRemovePhoto}
                    loading={photoBusy}
                    icon={<Trash2 className="h-3.5 w-3.5 text-[#F05D5E]" />}
                  >
                    Remove
                  </SecondaryButton>
                )}
              </div>
            </div>
          </Card>

          <Card title="Account Information">
            {user && (
              <dl className="space-y-2.5 text-xs">
                <div className="flex justify-between">
                  <dt className="text-textSecondary">Account ID</dt>
                  <dd className="font-mono text-white">
                    #{user.id}
                    {activeAccount ? ` (${activeAccount.account_number})` : ""}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-textSecondary">Account Created</dt>
                  <dd className="text-zinc-300">
                    {new Date(user.created_at).toLocaleDateString()}
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-textSecondary">Account Status</dt>
                  <dd>
                    <StatusBadge
                      label={user.status}
                      variant={user.status === "ACTIVE" ? "success" : "warning"}
                    />
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-textSecondary">Email Verification</dt>
                  <dd>
                    <StatusBadge
                      label={user.email_verified ? "VERIFIED" : "UNVERIFIED"}
                      variant={user.email_verified ? "success" : "warning"}
                    />
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-textSecondary">Phone Verification</dt>
                  <dd>
                    <StatusBadge
                      label={user.phone_verified ? "VERIFIED" : "UNVERIFIED"}
                      variant={user.phone_verified ? "success" : "neutral"}
                    />
                  </dd>
                </div>
                <div className="flex justify-between">
                  <dt className="text-textSecondary">KYC Level</dt>
                  <dd>
                    <StatusBadge
                      label={kycStatus.replace(/_/g, " ")}
                      variant={getKycBadgeVariant(kycStatus)}
                    />
                  </dd>
                </div>
              </dl>
            )}
          </Card>
        </div>

        {/* Right Column: Personal & Contact Edit Form */}
        <Card
          title="Personal & Contact Information"
          subtitle="Changing sensitive contact fields resets verification status for that field."
          className="lg:col-span-8"
        >
          <form onSubmit={handleSave} className="space-y-6">
            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="prof-full-name" className="block text-xs font-medium text-zinc-300">
                  Full Name
                </label>
                <input
                  id="prof-full-name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="prof-display-name" className="block text-xs font-medium text-zinc-300">
                  Display Name
                </label>
                <input
                  id="prof-display-name"
                  value={displayName}
                  onChange={(e) => setDisplayName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="prof-first-name" className="block text-xs font-medium text-zinc-300">
                  First Name
                </label>
                <input
                  id="prof-first-name"
                  value={firstName}
                  onChange={(e) => setFirstName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="prof-last-name" className="block text-xs font-medium text-zinc-300">
                  Last Name
                </label>
                <input
                  id="prof-last-name"
                  value={lastName}
                  onChange={(e) => setLastName(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="prof-dob" className="block text-xs font-medium text-zinc-300">
                  Date of Birth
                </label>
                <input
                  id="prof-dob"
                  type="date"
                  max={new Date().toISOString().split("T")[0]}
                  value={dateOfBirth}
                  onChange={(e) => setDateOfBirth(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
                />
              </div>

              <div>
                <label htmlFor="prof-nationality" className="block text-xs font-medium text-zinc-300">
                  Nationality
                </label>
                <input
                  id="prof-nationality"
                  value={nationality}
                  onChange={(e) => setNationality(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
                />
              </div>
            </div>

            <div className="border-t border-borderSubtle pt-4">
              <h3 className="mb-3 text-xs font-bold uppercase tracking-wider text-champagne">
                Contact & Residential Address
              </h3>
              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label htmlFor="prof-email" className="block text-xs font-medium text-zinc-300">
                    Registered Email
                  </label>
                  <input
                    id="prof-email"
                    value={user?.email ?? ""}
                    disabled
                    className="mt-1 w-full cursor-not-allowed rounded-lg border border-borderSubtle bg-obsidianPanel px-3 py-2 text-sm text-textSecondary"
                  />
                </div>

                <div>
                  <label htmlFor="prof-phone" className="block text-xs font-medium text-zinc-300">
                    Phone Number
                  </label>
                  <input
                    id="prof-phone"
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
                  />
                </div>

                <div>
                  <label htmlFor="prof-country" className="block text-xs font-medium text-zinc-300">
                    Country
                  </label>
                  <select
                    id="prof-country"
                    value={country}
                    onChange={(e) => setCountry(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
                  >
                    {COUNTRY_OPTIONS.map((c) => (
                      <option key={c.code} value={c.name}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label htmlFor="prof-state" className="block text-xs font-medium text-zinc-300">
                    State / Province
                  </label>
                  <input
                    id="prof-state"
                    value={stateProvince}
                    onChange={(e) => setStateProvince(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
                  />
                </div>

                <div>
                  <label htmlFor="prof-city" className="block text-xs font-medium text-zinc-300">
                    City
                  </label>
                  <input
                    id="prof-city"
                    value={city}
                    onChange={(e) => setCity(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
                  />
                </div>

                <div>
                  <label htmlFor="prof-postal" className="block text-xs font-medium text-zinc-300">
                    Postal Code
                  </label>
                  <input
                    id="prof-postal"
                    value={postalCode}
                    onChange={(e) => setPostalCode(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
                  />
                </div>
              </div>

              <div className="mt-4">
                <label htmlFor="prof-address" className="block text-xs font-medium text-zinc-300">
                  Residential Address
                </label>
                <input
                  id="prof-address"
                  value={residentialAddress}
                  onChange={(e) => setResidentialAddress(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
                />
              </div>
            </div>

            <PrimaryButton type="submit" loading={saving} className="px-5 py-2.5 text-sm">
              {saving ? "Saving..." : "Save Profile"}
            </PrimaryButton>
          </form>
        </Card>
      </div>
    </div>
  );
}
