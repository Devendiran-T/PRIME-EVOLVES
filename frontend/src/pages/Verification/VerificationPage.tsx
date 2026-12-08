import { useQuery, useQueryClient } from "@tanstack/react-query";
import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  FileCheck2,
  ShieldCheck,
} from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Card } from "../../components/common/Card";
import { DataTable, type DataTableColumn } from "../../components/common/DataTable";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { LoadingSkeleton } from "../../components/common/LoadingSkeleton";
import { PageHeader } from "../../components/common/PageHeader";
import { PrimaryButton } from "../../components/common/PrimaryButton";
import { SecondaryButton } from "../../components/common/SecondaryButton";
import { StatusBadge } from "../../components/common/StatusBadge";
import { DocumentUploadField } from "../../components/forms/DocumentUploadField";
import { COUNTRY_OPTIONS } from "../../constants/countries";
import { ROUTES } from "../../constants/routes";
import { extractApiErrorMessage } from "../../services/apiClient";
import { kycService, type KycSubmission } from "../../services/kycService";
import { useAuthStore } from "../../stores/useAuthStore";
import { useToastStore } from "../../stores/useToastStore";

function statusVariant(status: string) {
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

const SUBMISSION_COLUMNS: DataTableColumn<KycSubmission>[] = [
  {
    key: "ref",
    header: "Reference",
    render: (s) => (
      <span className="font-mono font-semibold text-white">
        {s.submission_reference}
      </span>
    ),
  },
  {
    key: "status",
    header: "Status",
    render: (s) => (
      <StatusBadge
        label={s.verification_status.replace(/_/g, " ")}
        variant={statusVariant(s.verification_status)}
      />
    ),
  },
  {
    key: "submitted",
    header: "Submitted",
    render: (s) => (
      <span className="font-mono text-textSecondary">
        {s.submitted_at ? new Date(s.submitted_at).toLocaleString() : "Draft"}
      </span>
    ),
  },
  {
    key: "reason",
    header: "Review Feedback",
    render: (s) => (
      <span className="text-xs text-zinc-300">{s.review_reason ?? "—"}</span>
    ),
  },
];

const WIZARD_STEPS = [
  { id: 1, label: "Personal Details" },
  { id: 2, label: "Identity Document" },
  { id: 3, label: "Address Verification" },
  { id: 4, label: "Review & Confirm" },
];

export function VerificationPage() {
  const prefersReducedMotion = useReducedMotion();
  const queryClient = useQueryClient();
  const user = useAuthStore((s) => s.user);
  const pushToast = useToastStore((s) => s.pushToast);

  const [step, setStep] = useState(1);
  const [formError, setFormError] = useState<string | null>(null);
  const [savingStep, setSavingStep] = useState(false);

  // Step 1 Personal Details
  const [firstName, setFirstName] = useState("");
  const [lastName, setLastName] = useState("");
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [country, setCountry] = useState(user?.country ?? "United Kingdom");
  const [nationality, setNationality] = useState("");
  const [stateProvince, setStateProvince] = useState("");
  const [city, setCity] = useState("");
  const [postalCode, setPostalCode] = useState("");
  const [residentialAddress, setResidentialAddress] = useState("");

  // Step 2 Identity Document
  const [idDocType, setIdDocType] = useState("PASSPORT");
  const [issuingCountry, setIssuingCountry] = useState(
    user?.country ?? "United Kingdom"
  );
  const [documentNumber, setDocumentNumber] = useState("");
  const [documentExpiry, setDocumentExpiry] = useState("");
  const [uploadingKey, setUploadingKey] = useState<string | null>(null);
  const [uploadProgress, setUploadProgress] = useState(0);

  // Step 3 Address Document
  const [addressDocType, setAddressDocType] = useState("UTILITY_BILL");
  const [addressIssueDate, setAddressIssueDate] = useState("");

  // Step 4 Consent
  const [consentAccepted, setConsentAccepted] = useState(false);

  const statusQuery = useQuery({
    queryKey: ["kyc-status"],
    queryFn: () => kycService.getStatus(),
    retry: false,
  });

  const reqQuery = useQuery({
    queryKey: ["kyc-requirements", country],
    queryFn: () => kycService.getRequirements(country),
    retry: false,
  });

  const submissionsQuery = useQuery({
    queryKey: ["kyc-submissions"],
    queryFn: () => kycService.listSubmissions(),
    retry: false,
  });

  useEffect(() => {
    const pd = statusQuery.data?.active_submission?.personal_details_json;
    if (!pd) return;
    setFirstName(pd.legal_first_name ?? "");
    setLastName(pd.legal_last_name ?? "");
    setDateOfBirth(pd.date_of_birth ?? "");
    setCountry(pd.country ?? "United Kingdom");
    setNationality(pd.nationality ?? "");
    setStateProvince(pd.state ?? "");
    setCity(pd.city ?? "");
    setPostalCode(pd.postal_code ?? "");
    setResidentialAddress(pd.residential_address ?? "");
  }, [statusQuery.data?.active_submission?.personal_details_json]);

  const statusData = statusQuery.data;
  const requirements = reqQuery.data;
  const overallStatus = statusData?.overall_status ?? "NOT_STARTED";
  const isLocked =
    overallStatus === "PENDING_REVIEW" ||
    overallStatus === "UNDER_REVIEW" ||
    overallStatus === "APPROVED";

  const idPolicy = requirements?.identity_documents.find(
    (d) => d.code === idDocType
  );
  const docs = statusData?.documents ?? [];
  const frontDoc = docs.find((d) => d.document_category === "IDENTITY_FRONT");
  const backDoc = docs.find((d) => d.document_category === "IDENTITY_BACK");
  const addressDoc = docs.find((d) => d.document_category === "ADDRESS_PROOF");

  const refreshKyc = () => {
    queryClient.invalidateQueries({ queryKey: ["kyc-status"] });
    queryClient.invalidateQueries({ queryKey: ["kyc-submissions"] });
  };

  const handleSaveStep1 = async () => {
    setFormError(null);
    if (!firstName.trim() || !lastName.trim() || !dateOfBirth || !city.trim() || !residentialAddress.trim()) {
      setFormError("Complete all mandatory personal details before continuing.");
      return;
    }
    if (new Date(dateOfBirth) >= new Date()) {
      setFormError("Date of birth must be in the past.");
      return;
    }

    setSavingStep(true);
    try {
      await kycService.savePersonalDetails({
        legal_first_name: firstName.trim(),
        legal_last_name: lastName.trim(),
        date_of_birth: dateOfBirth,
        country,
        nationality: nationality.trim() || undefined,
        state: stateProvince.trim() || undefined,
        city: city.trim(),
        postal_code: postalCode.trim() || undefined,
        residential_address: residentialAddress.trim(),
      });
      refreshKyc();
      setStep(2);
    } catch (err) {
      setFormError(extractApiErrorMessage(err));
    } finally {
      setSavingStep(false);
    }
  };

  const handleUpload = async (
    category: "IDENTITY_FRONT" | "IDENTITY_BACK" | "ADDRESS_PROOF",
    file: File
  ) => {
    setFormError(null);
    if (category === "IDENTITY_FRONT") {
      if (idPolicy?.requires_number && !documentNumber.trim()) {
        setFormError("Enter your document number before uploading.");
        return;
      }
      if (idPolicy?.requires_expiry && !documentExpiry) {
        setFormError("Enter the document expiration date before uploading.");
        return;
      }
    }
    if (category === "ADDRESS_PROOF" && !addressIssueDate) {
      setFormError("Enter the document issue date before uploading.");
      return;
    }

    const fd = new FormData();
    fd.append("file", file);
    fd.append(
      "document_type",
      category === "ADDRESS_PROOF" ? addressDocType : idDocType
    );
    fd.append("document_category", category);
    if (category !== "ADDRESS_PROOF") {
      if (documentExpiry) fd.append("document_expiry_date", documentExpiry);
      if (issuingCountry) fd.append("issuing_country", issuingCountry);
      if (documentNumber) fd.append("document_number", documentNumber);
    } else if (addressIssueDate) {
      fd.append("document_issue_date", addressIssueDate);
    }

    setUploadingKey(category);
    setUploadProgress(0);
    try {
      await kycService.uploadDocument(fd, setUploadProgress);
      refreshKyc();
      pushToast({
        title: "Document uploaded",
        message: "Document encrypted and attached to your submission.",
        tone: "success",
      });
    } catch (err) {
      setFormError(extractApiErrorMessage(err));
    } finally {
      setUploadingKey(null);
    }
  };

  const handleRemoveDocument = async (documentId: number) => {
    setFormError(null);
    try {
      await kycService.deleteDocument(documentId);
      refreshKyc();
    } catch (err) {
      setFormError(extractApiErrorMessage(err));
    }
  };

  const handleSubmitKyc = async () => {
    setFormError(null);
    if (!consentAccepted) {
      setFormError("Confirm the accuracy declaration before submitting.");
      return;
    }
    setSavingStep(true);
    try {
      await kycService.submitVerification({
        consent_accepted: true,
        identity_document_type: idDocType,
        address_document_type: addressDocType,
      });
      refreshKyc();
      pushToast({
        title: "KYC Submission Received",
        message: "Your documents are now pending compliance review.",
        tone: "success",
      });
    } catch (err) {
      setFormError(extractApiErrorMessage(err));
    } finally {
      setSavingStep(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="KYC & Identity Verification"
        subtitle="Complete personal details, encrypted document uploads, and track verification progress."
        badge={
          <StatusBadge
            label={overallStatus.replace(/_/g, " ")}
            variant={statusVariant(overallStatus)}
          />
        }
        actions={
          <Link
            to={ROUTES.PROFILE}
            className="rounded-lg border border-borderSubtle bg-obsidianPanel px-3.5 py-2 text-xs font-medium text-white hover:border-gold/40"
          >
            Edit Profile
          </Link>
        }
      />

      {statusQuery.isLoading ? (
        <Card>
          <LoadingSkeleton lines={4} />
        </Card>
      ) : (
        <>
          {/* Overview Metrics */}
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card title="Overall Status">
              <StatusBadge
                label={overallStatus.replace(/_/g, " ")}
                variant={statusVariant(overallStatus)}
              />
              <p className="mt-2 text-[11px] text-textSecondary">
                {statusData?.required_next_action}
              </p>
            </Card>
            <Card title="Identity Verification">
              <StatusBadge
                label={(statusData?.identity_status ?? "NOT_STARTED").replace(
                  /_/g,
                  " "
                )}
                variant={statusVariant(
                  statusData?.identity_status ?? "NOT_STARTED"
                )}
              />
            </Card>
            <Card title="Address Verification">
              <StatusBadge
                label={(statusData?.address_status ?? "NOT_STARTED").replace(
                  /_/g,
                  " "
                )}
                variant={statusVariant(
                  statusData?.address_status ?? "NOT_STARTED"
                )}
              />
            </Card>
            <Card title="Submitted Documents">
              <p className="font-mono text-xl font-bold text-white">
                {statusData?.documents_submitted_count ?? 0}
              </p>
              <p className="mt-1 text-[11px] text-textSecondary">
                {statusData?.last_updated_at
                  ? `Updated ${new Date(statusData.last_updated_at).toLocaleDateString()}`
                  : "Not started yet"}
              </p>
            </Card>
          </div>

          {statusData?.review_reason &&
            (overallStatus === "REJECTED" ||
              overallStatus === "RESUBMISSION_REQUIRED") && (
              <div
                role="alert"
                className="flex items-start gap-3 rounded-xl border border-amber-500/40 bg-amber-500/10 p-4 text-xs text-amber-200"
              >
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
                <div>
                  <p className="font-semibold text-white">
                    Compliance Review Feedback
                  </p>
                  <p className="mt-0.5">{statusData.review_reason}</p>
                </div>
              </div>
            )}

          {requirements && !requirements.supported && (
            <ErrorBanner
              title="Jurisdiction Restricted"
              message={
                requirements.restricted_reason ??
                "Verification is restricted in this jurisdiction."
              }
            />
          )}

          {/* Main 2-column Grid: Timeline + Step-by-Step Wizard */}
          <div className="grid gap-6 lg:grid-cols-12">
            {/* Progress Timeline */}
            <Card title="Verification Timeline" className="lg:col-span-4">
              <ol className="space-y-4">
                {(statusData?.timeline ?? []).map((item, idx) => (
                  <li key={item.key} className="flex items-start gap-3 text-xs">
                    <div
                      className={`mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border ${
                        item.completed
                          ? "border-[#20C997] bg-[#20C997]/15 text-[#20C997]"
                          : item.current
                          ? "border-gold bg-gold/15 text-champagne"
                          : "border-borderSubtle bg-obsidianPanel text-textSecondary"
                      }`}
                    >
                      {item.completed ? (
                        <CheckCircle2 className="h-3.5 w-3.5" />
                      ) : item.current ? (
                        <Clock className="h-3.5 w-3.5" />
                      ) : (
                        <span className="font-mono text-[10px]">{idx + 1}</span>
                      )}
                    </div>
                    <div>
                      <p
                        className={`font-semibold ${
                          item.completed || item.current
                            ? "text-white"
                            : "text-textSecondary"
                        }`}
                      >
                        {item.label}
                      </p>
                      {item.timestamp && (
                        <p className="mt-0.5 font-mono text-[10px] text-textSecondary">
                          {new Date(item.timestamp).toLocaleString()}
                        </p>
                      )}
                    </div>
                  </li>
                ))}
              </ol>
            </Card>

            {/* Step-by-Step Guided Wizard */}
            <Card
              title="Guided KYC Workflow"
              subtitle={
                isLocked
                  ? "Verification is submitted or approved; editing is locked."
                  : "Complete all 4 steps below to submit for review."
              }
              className="lg:col-span-8"
            >
              {/* Stepper Header */}
              <div className="mb-6 grid grid-cols-2 gap-2 sm:grid-cols-4">
                {WIZARD_STEPS.map((s) => (
                  <button
                    key={s.id}
                    type="button"
                    disabled={isLocked}
                    onClick={() => setStep(s.id)}
                    className={`rounded-xl border px-3 py-2 text-left text-xs transition ${
                      step === s.id
                        ? "border-gold/60 bg-gold/15 text-champagne"
                        : "border-borderSubtle bg-obsidianPanel text-textSecondary hover:text-white"
                    } disabled:opacity-60`}
                  >
                    <span className="block font-mono text-[10px] opacity-80">
                      STEP 0{s.id}
                    </span>
                    <span className="font-semibold">{s.label}</span>
                  </button>
                ))}
              </div>

              {formError && (
                <div className="mb-4">
                  <ErrorBanner title="Validation notice" message={formError} />
                </div>
              )}

              {isLocked ? (
                <div className="rounded-xl border border-gold/30 bg-gold/10 p-5 text-xs">
                  <div className="flex items-center gap-2 font-semibold text-champagne">
                    <ShieldCheck className="h-4 w-4" />
                    <span>
                      Submission Reference:{" "}
                      {statusData?.active_submission?.submission_reference}
                    </span>
                  </div>
                  <p className="mt-2 text-zinc-200">
                    {statusData?.required_next_action}
                  </p>
                </div>
              ) : (
                <AnimatePresence mode="wait">
                  <motion.div
                    key={step}
                    initial={prefersReducedMotion ? false : { opacity: 0, x: 8 }}
                    animate={{ opacity: 1, x: 0 }}
                    exit={prefersReducedMotion ? undefined : { opacity: 0, x: -8 }}
                    transition={{ duration: 0.18 }}
                  >
                    {step === 1 && (
                      <div className="space-y-4">
                        <div className="grid gap-4 sm:grid-cols-2">
                          <div>
                            <label htmlFor="kyc-first" className="block text-xs font-medium text-zinc-300">
                              Legal First Name
                            </label>
                            <input
                              id="kyc-first"
                              value={firstName}
                              onChange={(e) => setFirstName(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            />
                          </div>
                          <div>
                            <label htmlFor="kyc-last" className="block text-xs font-medium text-zinc-300">
                              Legal Last Name
                            </label>
                            <input
                              id="kyc-last"
                              value={lastName}
                              onChange={(e) => setLastName(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            />
                          </div>
                          <div>
                            <label htmlFor="kyc-dob" className="block text-xs font-medium text-zinc-300">
                              Date of Birth
                            </label>
                            <input
                              id="kyc-dob"
                              type="date"
                              max={new Date().toISOString().split("T")[0]}
                              value={dateOfBirth}
                              onChange={(e) => setDateOfBirth(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            />
                          </div>
                          <div>
                            <label htmlFor="kyc-country" className="block text-xs font-medium text-zinc-300">
                              Country of Residence
                            </label>
                            <select
                              id="kyc-country"
                              value={country}
                              onChange={(e) => setCountry(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            >
                              {COUNTRY_OPTIONS.map((c) => (
                                <option key={c.code} value={c.name}>
                                  {c.name}
                                </option>
                              ))}
                            </select>
                          </div>
                          <div>
                            <label htmlFor="kyc-nationality" className="block text-xs font-medium text-zinc-300">
                              Nationality
                            </label>
                            <input
                              id="kyc-nationality"
                              value={nationality}
                              onChange={(e) => setNationality(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            />
                          </div>
                          <div>
                            <label htmlFor="kyc-state" className="block text-xs font-medium text-zinc-300">
                              State / Province
                            </label>
                            <input
                              id="kyc-state"
                              value={stateProvince}
                              onChange={(e) => setStateProvince(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            />
                          </div>
                          <div>
                            <label htmlFor="kyc-city" className="block text-xs font-medium text-zinc-300">
                              City
                            </label>
                            <input
                              id="kyc-city"
                              value={city}
                              onChange={(e) => setCity(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            />
                          </div>
                          <div>
                            <label htmlFor="kyc-postal" className="block text-xs font-medium text-zinc-300">
                              Postal Code
                            </label>
                            <input
                              id="kyc-postal"
                              value={postalCode}
                              onChange={(e) => setPostalCode(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            />
                          </div>
                        </div>
                        <div>
                          <label htmlFor="kyc-address" className="block text-xs font-medium text-zinc-300">
                            Residential Address
                          </label>
                          <input
                            id="kyc-address"
                            value={residentialAddress}
                            onChange={(e) => setResidentialAddress(e.target.value)}
                            className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                          />
                        </div>
                        <div className="flex justify-end">
                          <PrimaryButton onClick={handleSaveStep1} loading={savingStep}>
                            Save & Continue
                          </PrimaryButton>
                        </div>
                      </div>
                    )}

                    {step === 2 && (
                      <div className="space-y-4">
                        <div className="grid gap-4 sm:grid-cols-2">
                          <div>
                            <label htmlFor="kyc-id-type" className="block text-xs font-medium text-zinc-300">
                              Document Type
                            </label>
                            <select
                              id="kyc-id-type"
                              value={idDocType}
                              onChange={(e) => setIdDocType(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            >
                              {(requirements?.identity_documents ?? []).map((doc) => (
                                <option key={doc.code} value={doc.code}>
                                  {doc.label}
                                </option>
                              ))}
                            </select>
                          </div>
                          <div>
                            <label htmlFor="kyc-issuing" className="block text-xs font-medium text-zinc-300">
                              Issuing Country
                            </label>
                            <input
                              id="kyc-issuing"
                              value={issuingCountry}
                              onChange={(e) => setIssuingCountry(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            />
                          </div>
                          <div>
                            <label htmlFor="kyc-doc-number" className="block text-xs font-medium text-zinc-300">
                              Document Number
                            </label>
                            <input
                              id="kyc-doc-number"
                              value={documentNumber}
                              onChange={(e) => setDocumentNumber(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 font-mono text-sm text-white"
                            />
                          </div>
                          <div>
                            <label htmlFor="kyc-doc-expiry" className="block text-xs font-medium text-zinc-300">
                              Expiration Date
                            </label>
                            <input
                              id="kyc-doc-expiry"
                              type="date"
                              value={documentExpiry}
                              onChange={(e) => setDocumentExpiry(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            />
                          </div>
                        </div>

                        <DocumentUploadField
                          label="Identity Document — Front Side"
                          helperText="JPG, JPEG, PNG, or PDF up to 10 MB"
                          existingDoc={frontDoc}
                          uploading={uploadingKey === "IDENTITY_FRONT"}
                          progress={uploadProgress}
                          onSelectFile={(f) => handleUpload("IDENTITY_FRONT", f)}
                          onRemove={handleRemoveDocument}
                        />

                        {idPolicy?.requires_back && (
                          <DocumentUploadField
                            label="Identity Document — Back Side"
                            helperText="Required for National ID / Driving Licence"
                            existingDoc={backDoc}
                            uploading={uploadingKey === "IDENTITY_BACK"}
                            progress={uploadProgress}
                            onSelectFile={(f) => handleUpload("IDENTITY_BACK", f)}
                            onRemove={handleRemoveDocument}
                          />
                        )}

                        <div className="flex justify-between pt-2">
                          <SecondaryButton onClick={() => setStep(1)}>
                            Back
                          </SecondaryButton>
                          <PrimaryButton onClick={() => setStep(3)}>
                            Continue to Address
                          </PrimaryButton>
                        </div>
                      </div>
                    )}

                    {step === 3 && (
                      <div className="space-y-4">
                        <div className="grid gap-4 sm:grid-cols-2">
                          <div>
                            <label htmlFor="kyc-addr-type" className="block text-xs font-medium text-zinc-300">
                              Address Proof Type
                            </label>
                            <select
                              id="kyc-addr-type"
                              value={addressDocType}
                              onChange={(e) => setAddressDocType(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            >
                              {(requirements?.address_documents ?? []).map((doc) => (
                                <option key={doc.code} value={doc.code}>
                                  {doc.label}
                                </option>
                              ))}
                            </select>
                          </div>
                          <div>
                            <label htmlFor="kyc-addr-date" className="block text-xs font-medium text-zinc-300">
                              Document Issue Date (Max {requirements?.address_max_age_days ?? 90} days old)
                            </label>
                            <input
                              id="kyc-addr-date"
                              type="date"
                              max={new Date().toISOString().split("T")[0]}
                              value={addressIssueDate}
                              onChange={(e) => setAddressIssueDate(e.target.value)}
                              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white"
                            />
                          </div>
                        </div>

                        <DocumentUploadField
                          label="Proof of Address Document"
                          helperText="JPG, JPEG, PNG, or PDF up to 10 MB"
                          existingDoc={addressDoc}
                          uploading={uploadingKey === "ADDRESS_PROOF"}
                          progress={uploadProgress}
                          onSelectFile={(f) => handleUpload("ADDRESS_PROOF", f)}
                          onRemove={handleRemoveDocument}
                        />

                        <div className="flex justify-between pt-2">
                          <SecondaryButton onClick={() => setStep(2)}>
                            Back
                          </SecondaryButton>
                          <PrimaryButton onClick={() => setStep(4)}>
                            Review & Confirm
                          </PrimaryButton>
                        </div>
                      </div>
                    )}

                    {step === 4 && (
                      <div className="space-y-4 text-xs">
                        <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-4">
                          <div className="flex items-center justify-between">
                            <span className="font-semibold text-white">
                              1. Personal Information
                            </span>
                            <button
                              type="button"
                              onClick={() => setStep(1)}
                              className="text-champagne hover:underline"
                            >
                              Edit
                            </button>
                          </div>
                          <p className="mt-2 text-textSecondary">
                            {firstName} {lastName} · DOB: {dateOfBirth || "—"} ·{" "}
                            {city}, {country}
                          </p>
                        </div>

                        <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-4">
                          <div className="flex items-center justify-between">
                            <span className="font-semibold text-white">
                              2. Uploaded Documents
                            </span>
                            <button
                              type="button"
                              onClick={() => setStep(2)}
                              className="text-champagne hover:underline"
                            >
                              Edit
                            </button>
                          </div>
                          <ul className="mt-2 space-y-1 text-textSecondary">
                            {docs.length === 0 ? (
                              <li>No documents attached yet.</li>
                            ) : (
                              docs.map((d) => (
                                <li key={d.id} className="flex items-center gap-2">
                                  <FileCheck2 className="h-3.5 w-3.5 text-[#20C997]" />
                                  <span>
                                    {d.document_category}: {d.original_filename}
                                  </span>
                                </li>
                              ))
                            )}
                          </ul>
                        </div>

                        <label className="flex items-start gap-2.5 rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5 text-zinc-200">
                          <input
                            type="checkbox"
                            checked={consentAccepted}
                            onChange={(e) => setConsentAccepted(e.target.checked)}
                            className="mt-0.5 rounded border-borderSubtle bg-obsidian"
                          />
                          <span>
                            I confirm that all submitted identity details and documents are authentic, accurate, and belong to me.
                          </span>
                        </label>

                        <div className="flex justify-between pt-2">
                          <SecondaryButton onClick={() => setStep(3)}>
                            Back
                          </SecondaryButton>
                          <PrimaryButton
                            onClick={handleSubmitKyc}
                            loading={savingStep}
                          >
                            Submit Verification
                          </PrimaryButton>
                        </div>
                      </div>
                    )}
                  </motion.div>
                </AnimatePresence>
              )}
            </Card>
          </div>

          {/* Submission History */}
          <div className="space-y-3">
            <h2 className="text-sm font-bold text-white">Submission History</h2>
            <DataTable
              columns={SUBMISSION_COLUMNS}
              rows={submissionsQuery.data ?? []}
              rowKey={(s) => s.id}
              isLoading={submissionsQuery.isLoading}
              emptyTitle="No submissions yet"
              emptyDescription="Your KYC submission records and review history will appear here."
            />
          </div>
        </>
      )}
    </div>
  );
}
