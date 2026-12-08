import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ProfilePage } from "../pages/Profile/ProfilePage";
import { VerificationPage } from "../pages/Verification/VerificationPage";
import { kycService } from "../services/kycService";
import { userService } from "../services/userService";
import { useAuthStore } from "../stores/useAuthStore";

function renderPage(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

describe("PRD 03 Profile, Photo Management & KYC Verification", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({
      accessToken: "token",
      isInitializing: false,
      user: {
        id: 7,
        email: "kyc@example.com",
        full_name: "Alex Morgan",
        phone: "+44 7700900123",
        country: "United Kingdom",
        status: "ACTIVE",
        email_verified: true,
        phone_verified: false,
        kyc_status: "NOT_STARTED",
        roles: ["USER"],
        last_login_at: null,
        created_at: "2026-12-08T00:00:00Z",
      },
    });
  });

  it("renders ProfilePage with initials, photo validation, and extended fields", async () => {
    vi.spyOn(userService, "getMe").mockResolvedValue(useAuthStore.getState().user!);
    vi.spyOn(userService, "getProfile").mockResolvedValue({
      user_id: 7,
      first_name: "Alex",
      last_name: "Morgan",
      display_name: "AlexM",
      date_of_birth: "1992-05-14",
      country_code: "GB",
      nationality: "British",
      state: "London",
      city: "London",
      postal_code: "EC1A 1BB",
      residential_address: "10 Bishopsgate",
      preferred_language: "en",
      timezone: "UTC",
      avatar_url: null,
      profile_photo_reference: null,
    });

    renderPage(<ProfilePage />);

    expect(await screen.findByText("AM")).toBeInTheDocument();
    expect(screen.getByLabelText(/Residential Address/i)).toHaveValue(
      "10 Bishopsgate"
    );

    const fileInput = screen.getByLabelText(/Upload profile photo/i);
    const badFile = new File(["MZ"], "evil.exe", {
      type: "application/x-msdownload",
    });
    fireEvent.change(fileInput, { target: { files: [badFile] } });
    expect(
      await screen.findByText(/Profile photo must be JPG or PNG/i)
    ).toBeInTheDocument();
  });

  it("guides user through KYC steps and adjusts document fields per document type", async () => {
    vi.spyOn(kycService, "getStatus").mockResolvedValue({
      overall_status: "RESUBMISSION_REQUIRED",
      identity_status: "RESUBMISSION_REQUIRED",
      address_status: "RESUBMISSION_REQUIRED",
      documents_submitted_count: 1,
      last_updated_at: "2026-12-08T00:00:00Z",
      required_next_action: "Review the feedback and submit updated verification documents.",
      review_reason: "Address bill was blurry.",
      active_submission: {
        id: 1,
        submission_reference: "KYC-ABC123",
        verification_status: "RESUBMISSION_REQUIRED",
        identity_status: "RESUBMISSION_REQUIRED",
        address_status: "RESUBMISSION_REQUIRED",
        personal_details_json: {
          legal_first_name: "Alex",
          legal_last_name: "Morgan",
          date_of_birth: "1992-05-14",
          country: "United Kingdom",
          nationality: "British",
          state: "London",
          city: "London",
          postal_code: "EC1A 1BB",
          residential_address: "10 Bishopsgate",
        },
        document_metadata_json: null,
        review_reason: "Address bill was blurry.",
        submitted_at: "2026-12-08T00:00:00Z",
        reviewed_at: "2026-12-08T01:00:00Z",
        created_at: "2026-12-08T00:00:00Z",
        updated_at: "2026-12-08T01:00:00Z",
      },
      documents: [],
      timeline: [],
      review_history: [],
    });

    vi.spyOn(kycService, "getRequirements").mockResolvedValue({
      country: "United Kingdom",
      supported: true,
      restricted_reason: null,
      nationality_required: true,
      postal_code_required: true,
      address_max_age_days: 90,
      real_money_authorized: false,
      identity_documents: [
        {
          code: "PASSPORT",
          label: "Passport",
          requires_front: true,
          requires_back: false,
          requires_expiry: true,
          requires_number: true,
        },
        {
          code: "NATIONAL_ID",
          label: "National Identity Card",
          requires_front: true,
          requires_back: true,
          requires_expiry: true,
          requires_number: true,
        },
      ],
      address_documents: [
        { code: "UTILITY_BILL", label: "Utility Bill", max_age_days: 90 },
      ],
    });

    vi.spyOn(kycService, "listSubmissions").mockResolvedValue([]);
    const saveStep1Spy = vi
      .spyOn(kycService, "savePersonalDetails")
      .mockResolvedValue({
        overall_status: "INCOMPLETE",
        identity_status: "NOT_STARTED",
        address_status: "NOT_STARTED",
        documents_submitted_count: 0,
        last_updated_at: null,
        required_next_action: "Complete Step 2",
        review_reason: null,
        active_submission: null,
        documents: [],
        timeline: [],
        review_history: [],
      });

    renderPage(<VerificationPage />);

    expect(
      await screen.findByText(/Address bill was blurry\./i)
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Save & Continue/i }));
    await waitFor(() => {
      expect(saveStep1Spy).toHaveBeenCalled();
    });

    const docTypeSelect = await screen.findByLabelText(/Document Type/i);

    // Passport hides Back Side upload; National ID shows Back Side upload
    expect(
      screen.queryByText(/Identity Document — Back Side/i)
    ).not.toBeInTheDocument();

    fireEvent.change(docTypeSelect, {
      target: { value: "NATIONAL_ID" },
    });
    expect(
      screen.getByText(/Identity Document — Back Side/i)
    ).toBeInTheDocument();
  });
});
