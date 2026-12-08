import { apiClient } from "./apiClient";

export interface BackendNotification {
  id: number;
  category: string;
  title: string;
  message: string;
  tone: string;
  is_read: boolean;
  created_at: string;
}

export interface NotificationPreferenceItem {
  channel: string;
  category: string;
  is_enabled: boolean;
}

export const notificationService = {
  async list(params?: {
    category?: string;
    search?: string;
    unread_only?: boolean;
  }): Promise<BackendNotification[]> {
    const { data } = await apiClient.get<BackendNotification[]>("/notifications", {
      params,
    });
    return data;
  },

  async getUnreadCount(): Promise<number> {
    const { data } = await apiClient.get<{ unread_count: number }>(
      "/notifications/unread-count"
    );
    return data.unread_count;
  },

  async markRead(id: number): Promise<void> {
    await apiClient.patch(`/notifications/${id}/read`);
  },

  async markUnread(id: number): Promise<void> {
    await apiClient.patch(`/notifications/${id}/unread`);
  },

  async markAllRead(): Promise<void> {
    await apiClient.post("/notifications/mark-all-read");
  },

  async deleteNotification(id: number): Promise<void> {
    await apiClient.delete(`/notifications/${id}`);
  },

  async getPreferences(): Promise<NotificationPreferenceItem[]> {
    const { data } = await apiClient.get<NotificationPreferenceItem[]>(
      "/notifications/preferences"
    );
    return data;
  },

  async updatePreferences(
    preferences: NotificationPreferenceItem[]
  ): Promise<NotificationPreferenceItem[]> {
    const { data } = await apiClient.put<NotificationPreferenceItem[]>(
      "/notifications/preferences",
      { preferences }
    );
    return data;
  },
};
