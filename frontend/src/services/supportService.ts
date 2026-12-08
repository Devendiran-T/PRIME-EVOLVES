import { apiClient } from "./apiClient";

export interface SupportMessage {
  id: number;
  sender_type: string;
  message_content: string;
  created_at: string;
}

export interface SupportAttachment {
  id: number;
  file_reference: string;
  original_filename: string;
  mime_type: string;
  file_size: number;
  created_at: string;
}

export interface SupportTicket {
  id: number;
  ticket_reference: string;
  subject: string;
  category: string;
  priority: string;
  status: string;
  related_reference: string | null;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
  closed_at: string | null;
  messages?: SupportMessage[];
  attachments?: SupportAttachment[];
  status_history?: Array<{
    previous_status: string | null;
    new_status: string;
    changed_by: string;
    reason: string | null;
    created_at: string;
  }>;
}

export interface SupportConversation {
  conversation_reference: string;
  status: string;
  agent_available: boolean;
  queue_position: number | null;
  availability_message: string;
  messages: SupportMessage[];
  created_at: string;
}

export interface FaqArticle {
  id: number;
  title: string;
  category: string;
  summary: string;
  content: string;
  helpful_count: number;
  not_helpful_count: number;
  updated_at: string;
}

export const supportService = {
  async listFaqs(params?: { category?: string; q?: string }): Promise<FaqArticle[]> {
    const url = params?.q ? "/support/faqs/search" : "/support/faqs";
    const { data } = await apiClient.get<FaqArticle[]>(url, { params });
    return data;
  },

  async rateFaq(articleId: number, helpful: boolean): Promise<FaqArticle> {
    const { data } = await apiClient.post<FaqArticle>(
      `/support/faqs/${articleId}/feedback`,
      { helpful }
    );
    return data;
  },

  async listTickets(status?: string): Promise<SupportTicket[]> {
    const { data } = await apiClient.get<SupportTicket[]>("/support/tickets", {
      params: status ? { status } : undefined,
    });
    return data;
  },

  async createTicket(payload: {
    subject: string;
    category: string;
    priority: "LOW" | "NORMAL" | "HIGH" | "URGENT";
    description: string;
    related_reference?: string;
  }): Promise<SupportTicket> {
    const { data } = await apiClient.post<SupportTicket>("/support/tickets", payload);
    return data;
  },

  async getTicketDetail(ticketReference: string): Promise<SupportTicket> {
    const { data } = await apiClient.get<SupportTicket>(
      `/support/tickets/${encodeURIComponent(ticketReference)}`
    );
    return data;
  },

  async replyToTicket(
    ticketReference: string,
    message: string
  ): Promise<SupportTicket> {
    const { data } = await apiClient.post<SupportTicket>(
      `/support/tickets/${encodeURIComponent(ticketReference)}/messages`,
      { message }
    );
    return data;
  },

  async uploadAttachment(
    ticketReference: string,
    file: File
  ): Promise<SupportAttachment> {
    const form = new FormData();
    form.append("file", file);
    const { data } = await apiClient.post<SupportAttachment>(
      `/support/tickets/${encodeURIComponent(ticketReference)}/attachments`,
      form,
      { headers: { "Content-Type": "multipart/form-data" } }
    );
    return data;
  },

  async reopenTicket(ticketReference: string): Promise<SupportTicket> {
    const { data } = await apiClient.post<SupportTicket>(
      `/support/tickets/${encodeURIComponent(ticketReference)}/reopen`
    );
    return data;
  },

  async startChat(): Promise<SupportConversation> {
    const { data } = await apiClient.post<SupportConversation>("/support/chat/start");
    return data;
  },

  async sendChatMessage(
    conversationReference: string,
    message: string
  ): Promise<SupportConversation> {
    const { data } = await apiClient.post<SupportConversation>(
      `/support/chat/${encodeURIComponent(conversationReference)}/messages`,
      { message }
    );
    return data;
  },

  async closeChat(conversationReference: string): Promise<SupportConversation> {
    const { data } = await apiClient.post<SupportConversation>(
      `/support/chat/${encodeURIComponent(conversationReference)}/close`
    );
    return data;
  },
};
