import { apiClient } from "./apiClient";
import type { CombinedProfile } from "../types/auth";

export interface IdentityDocumentRequirement {
  code: string;
  label: string;
  requires_front: boolean;
  requires_back: boolean;
  requires_expiry: boolean;
  requires_number: boolean;
}

export interface AddressDocumentRequirement {
  code: string;
  label: string;
  max_age_days: number;
}

export interface KycRequirements {
  country: string;
  supported: boolean;
  restricted_reason: string | null;
  nationality_required: boolean;
  postal_code_required: boolean;
  address_max_age_days: number;
  real_money_authorized: boolean;
  identity_documents: IdentityDocumentRequirement[];
  address_documents: AddressDocumentRequirement[];
}

export interface KycDocument {
  id: number;
  submission_id: number;
  document_type: string;
  document_category: string;
  original_filename: string;
  mime_type: string;
  file_size: number;
  document_expiry_date: string | null;
  document_issue_date: string | null;
  document_status: string;
  uploaded_at: string;
  download_url: string;
}

export interface KycSubmission {
  id: number;
  submission_reference: string;
  verification_status: string;
  identity_status: string;
  address_status: string;
  personal_details_json: Record<string, string | null> | null;
  document_metadata_json: Record<string, string | null> | null;
  review_reason: string | null;
  submitted_at: string | null;
  reviewed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface KycTimelineStep {
  key: string;
  label: string;
  completed: boolean;
  current: boolean;
  timestamp: string | null;
}

export interface KycReviewHistory {
  id: number;
  previous_status: string;
  new_status: string;
  review_reason: string | null;
  created_at: string;
}

export interface KycStatusResponse {
  overall_status: string;
  identity_status: string;
  address_status: string;
  documents_submitted_count: number;
  last_updated_at: string | null;
  required_next_action: string;
  review_reason: string | null;
  active_submission: KycSubmission | null;
  documents: KycDocument[];
  timeline: KycTimelineStep[];
  review_history: KycReviewHistory[];
}

export interface KycPersonalDetailsPayload {
  legal_first_name: string;
  legal_last_name: string;
  date_of_birth: string;
  country: string;
  nationality?: string;
  state?: string;
  city: string;
  postal_code?: string;
  residential_address: string;
}

export const kycService = {
  async getCombinedProfile(): Promise<CombinedProfile> {
    const { data } = await apiClient.get<CombinedProfile>("/profile/me");
    return data;
  },

  async uploadProfilePhoto(file: File): Promise<CombinedProfile> {
    const formData = new FormData();
    formData.append("file", file);
    const { data } = await apiClient.post<CombinedProfile>("/profile/photo", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return data;
  },

  async fetchProfilePhotoBlob(): Promise<Blob> {
    const { data } = await apiClient.get<Blob>("/profile/photo", {
      responseType: "blob",
    });
    return data;
  },

  async removeProfilePhoto(): Promise<CombinedProfile> {
    const { data } = await apiClient.delete<CombinedProfile>("/profile/photo");
    return data;
  },

  async getStatus(): Promise<KycStatusResponse> {
    const { data } = await apiClient.get<KycStatusResponse>("/kyc/status");
    return data;
  },

  async getRequirements(country?: string): Promise<KycRequirements> {
    const { data } = await apiClient.get<KycRequirements>("/kyc/requirements", {
      params: country ? { country } : undefined,
    });
    return data;
  },

  async savePersonalDetails(
    payload: KycPersonalDetailsPayload
  ): Promise<KycStatusResponse> {
    const { data } = await apiClient.post<KycStatusResponse>(
      "/kyc/personal-details",
      payload
    );
    return data;
  },

  async uploadDocument(
    formData: FormData,
    onProgress?: (pct: number) => void
  ): Promise<KycDocument> {
    const { data } = await apiClient.post<KycDocument>("/kyc/documents", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress: (evt) => {
        if (onProgress && evt.total) {
          onProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    });
    return data;
  },

  async deleteDocument(documentId: number): Promise<void> {
    await apiClient.delete(`/kyc/documents/${documentId}`);
  },

  async submitVerification(payload: {
    consent_accepted: boolean;
    identity_document_type: string;
    address_document_type: string;
  }): Promise<KycStatusResponse> {
    const { data } = await apiClient.post<KycStatusResponse>("/kyc/submit", payload);
    return data;
  },

  async listSubmissions(): Promise<KycSubmission[]> {
    const { data } = await apiClient.get<KycSubmission[]>("/kyc/submissions");
    return data;
  },
};
