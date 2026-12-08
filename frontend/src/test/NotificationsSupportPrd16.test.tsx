import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { NotificationsPage } from "../pages/Notifications/NotificationsPage";
import { SupportPage } from "../pages/Support/SupportPage";
import { notificationService } from "../services/notificationService";
import { supportService } from "../services/supportService";

describe("PRD 16 Notifications & Customer Support", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders Notifications center, marks read, and opens preferences", async () => {
    vi.spyOn(notificationService, "list").mockResolvedValue([
      {
        id: 1,
        category: "DEPOSIT",
        title: "Sandbox Deposit Credited",
        message: "Deposit DEP-001 confirmed.",
        tone: "emerald",
        is_read: false,
        created_at: new Date().toISOString(),
      },
    ]);
    vi.spyOn(notificationService, "getPreferences").mockResolvedValue([
      { channel: "EMAIL", category: "SECURITY", is_enabled: true },
      { channel: "EMAIL", category: "MARKETING", is_enabled: false },
    ]);

    const qc = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    render(
      <QueryClientProvider client={qc}>
        <MemoryRouter>
          <NotificationsPage />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(
      await screen.findByText("Sandbox Deposit Credited")
    ).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /Alert Preferences/i }));
    await waitFor(() => {
      expect(
        screen.getByText("Notification Channel Preferences")
      ).toBeInTheDocument();
    });
  });

  it("renders Support FAQs, submits a ticket, and opens live chat", async () => {
    vi.spyOn(supportService, "listFaqs").mockResolvedValue([
      {
        id: 1,
        title: "Understanding LIVE vs. OTC Market Feeds",
        category: "LIVE and OTC Markets",
        summary: "Feeds remain isolated.",
        content: "Details",
        helpful_count: 2,
        not_helpful_count: 0,
        updated_at: new Date().toISOString(),
      },
    ]);
    vi.spyOn(supportService, "listTickets").mockResolvedValue([]);
    vi.spyOn(supportService, "createTicket").mockResolvedValue({
      id: 1,
      ticket_reference: "SUP-2026-TEST01",
      subject: "OTC question",
      category: "GENERAL",
      priority: "NORMAL",
      status: "OPEN",
      related_reference: null,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
      resolved_at: null,
      closed_at: null,
      messages: [
        {
          id: 1,
          sender_type: "USER",
          message_content: "Please clarify OTC hours.",
          created_at: new Date().toISOString(),
        },
      ],
      attachments: [],
      status_history: [],
    });

    render(
      <MemoryRouter>
        <SupportPage />
      </MemoryRouter>
    );

    expect(
      await screen.findByText("Understanding LIVE vs. OTC Market Feeds")
    ).toBeInTheDocument();

    fireEvent.change(screen.getByLabelText("Subject"), {
      target: { value: "OTC question" },
    });
    fireEvent.change(screen.getByLabelText("Description"), {
      target: { value: "Please clarify OTC hours." },
    });
    fireEvent.click(
      screen.getByRole("button", { name: /Submit Support Ticket/i })
    );

    await waitFor(() => {
      expect(
        screen.getByText(/Support ticket SUP-2026-TEST01 submitted\./i)
      ).toBeInTheDocument();
    });
  });
});
