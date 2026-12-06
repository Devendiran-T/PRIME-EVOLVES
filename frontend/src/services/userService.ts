import { apiClient } from "./apiClient";
import type { AuthUser, UserProfile, UserSettings } from "../types/auth";

export const userService = {
  async getMe(): Promise<AuthUser> {
    const { data } = await apiClient.get<AuthUser>("/users/me");
    return data;
  },

  async updateMe(payload: {
    full_name?: string;
    phone?: string;
    country?: string;
  }): Promise<AuthUser> {
    const { data } = await apiClient.patch<AuthUser>("/users/me", payload);
    return data;
  },

  async getProfile(): Promise<UserProfile> {
    const { data } = await apiClient.get<UserProfile>("/users/me/profile");
    return data;
  },

  async updateProfile(payload: Partial<UserProfile>): Promise<UserProfile> {
    const { data } = await apiClient.patch<UserProfile>(
      "/users/me/profile",
      payload
    );
    return data;
  },

  async getSettings(): Promise<UserSettings> {
    const { data } = await apiClient.get<UserSettings>("/users/me/settings");
    return data;
  },

  async updateSettings(payload: Partial<UserSettings>): Promise<UserSettings> {
    const { data } = await apiClient.patch<UserSettings>(
      "/users/me/settings",
      payload
    );
    return data;
  },
};
