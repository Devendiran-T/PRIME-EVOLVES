import { apiClient } from "./apiClient";
import type {
  AuthUser,
  RegisterResponse,
  SessionInfo,
  TokenResponse,
} from "../types/auth";

export interface RegisterPayload {
  full_name: string;
  email: string;
  password: string;
  confirm_password: string;
  country: string;
  phone?: string;
  terms_accepted: boolean;
}

export interface LoginPayload {
  email: string;
  password: string;
  remember_me: boolean;
}

export const authService = {
  async register(payload: RegisterPayload): Promise<RegisterResponse> {
    const { data } = await apiClient.post<RegisterResponse>(
      "/auth/register",
      payload
    );
    return data;
  },

  async login(payload: LoginPayload): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>("/auth/login", payload);
    return data;
  },

  async refresh(): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>("/auth/refresh", {});
    return data;
  },

  async logout(): Promise<void> {
    await apiClient.post("/auth/logout", {});
  },

  async logoutAll(): Promise<{ message: string }> {
    const { data } = await apiClient.post<{ message: string }>(
      "/auth/logout-all",
      {}
    );
    return data;
  },

  async getMe(): Promise<AuthUser> {
    const { data } = await apiClient.get<AuthUser>("/auth/me");
    return data;
  },

  async forgotPassword(email: string): Promise<{ message: string; dev_token?: string | null }> {
    const { data } = await apiClient.post<{ message: string; dev_token?: string | null }>(
      "/auth/forgot-password",
      { email }
    );
    return data;
  },

  async resetPassword(payload: {
    token: string;
    new_password: string;
    confirm_password: string;
  }): Promise<{ message: string }> {
    const { data } = await apiClient.post<{ message: string }>(
      "/auth/reset-password",
      payload
    );
    return data;
  },

  async verifyEmail(token: string): Promise<{ message: string }> {
    const { data } = await apiClient.post<{ message: string }>(
      "/auth/verify-email",
      { token }
    );
    return data;
  },

  async resendVerification(email: string): Promise<{ message: string; dev_token?: string | null }> {
    const { data } = await apiClient.post<{ message: string; dev_token?: string | null }>(
      "/auth/resend-verification",
      { email }
    );
    return data;
  },

  async changePassword(payload: {
    current_password: string;
    new_password: string;
    confirm_password: string;
  }): Promise<{ message: string }> {
    const { data } = await apiClient.post<{ message: string }>(
      "/auth/change-password",
      payload
    );
    return data;
  },

  async listSessions(): Promise<SessionInfo[]> {
    const { data } = await apiClient.get<SessionInfo[]>("/auth/sessions");
    return data;
  },

  async revokeSession(sessionId: number): Promise<{ message: string }> {
    const { data } = await apiClient.delete<{ message: string }>(
      `/auth/sessions/${sessionId}`
    );
    return data;
  },
};
