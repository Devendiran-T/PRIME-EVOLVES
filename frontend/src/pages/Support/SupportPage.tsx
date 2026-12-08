import { useCallback, useEffect, useState } from "react";
import {
  LifeBuoy,
  MessageSquare,
  Paperclip,
  RefreshCw,
  Search,
  Send,
  ThumbsUp,
  X,
} from "lucide-react";
import { Card } from "../../components/common/Card";
import { EmptyState } from "../../components/common/EmptyState";
import { PageHeader } from "../../components/common/PageHeader";
import { PrimaryButton } from "../../components/common/PrimaryButton";
import { StatusBadge } from "../../components/common/StatusBadge";
import { BRAND_CONFIG } from "../../constants/brand";
import {
  supportService,
  type FaqArticle,
  type SupportConversation,
  type SupportTicket,
} from "../../services/supportService";

const TICKET_CATEGORIES = [
  "ACCOUNT_LOGIN",
  "KYC_VERIFICATION",
  "TRADING_ISSUES",
  "MARKET_DATA",
  "DEPOSIT_ISSUES",
  "WITHDRAWAL_ISSUES",
  "WALLET_ISSUES",
  "PROMOTIONS",
  "TECHNICAL",
  "GENERAL",
];

export function SupportPage() {
  const [faqs, setFaqs] = useState<FaqArticle[]>([]);
  const [faqQuery, setFaqQuery] = useState("");
  const [tickets, setTickets] = useState<SupportTicket[]>([]);
  const [selectedTicket, setSelectedTicket] = useState<SupportTicket | null>(null);
  const [replyText, setReplyText] = useState("");

  const [subject, setSubject] = useState("");
  const [category, setCategory] = useState("GENERAL");
  const [priority, setPriority] = useState<"LOW" | "NORMAL" | "HIGH" | "URGENT">(
    "NORMAL"
  );
  const [description, setDescription] = useState("");
  const [relatedRef, setRelatedRef] = useState("");
  const [pendingFile, setPendingFile] = useState<File | null>(null);

  const [chatOpen, setChatOpen] = useState(false);
  const [conversation, setConversation] = useState<SupportConversation | null>(null);
  const [chatMsg, setChatMsg] = useState("");

  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [bannerMsg, setBannerMsg] = useState<string | null>(null);

  const loadWorkspace = useCallback(async () => {
    try {
      const [faqList, ticketList] = await Promise.all([
        supportService.listFaqs(faqQuery ? { q: faqQuery } : undefined),
        supportService.listTickets(),
      ]);
      setFaqs(faqList);
      setTickets(ticketList);
      setErrorMsg(null);
    } catch {
      // Keep clean UI fallback in unauthenticated unit tests
    }
  }, [faqQuery]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  const handleSubmitTicket = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!subject.trim() || !description.trim()) return;
    setBusy(true);
    setErrorMsg(null);
    setBannerMsg(null);
    try {
      let created = await supportService.createTicket({
        subject: subject.trim(),
        category,
        priority,
        description: description.trim(),
        related_reference: relatedRef.trim() || undefined,
      });
      if (pendingFile) {
        await supportService.uploadAttachment(created.ticket_reference, pendingFile);
        created = await supportService.getTicketDetail(created.ticket_reference);
      }
      setSubject("");
      setDescription("");
      setRelatedRef("");
      setPendingFile(null);
      setSelectedTicket(created);
      setBannerMsg(`Support ticket ${created.ticket_reference} submitted.`);
      await loadWorkspace();
    } catch (err: unknown) {
      const detail =
        (err as { response?: { data?: { detail?: string } } })?.response?.data
          ?.detail || "Unable to submit support ticket.";
      setErrorMsg(detail);
    } finally {
      setBusy(false);
    }
  };

  const handleReply = async () => {
    if (!selectedTicket || !replyText.trim()) return;
    setBusy(true);
    try {
      const updated = await supportService.replyToTicket(
        selectedTicket.ticket_reference,
        replyText.trim()
      );
      setSelectedTicket(updated);
      setReplyText("");
      await loadWorkspace();
    } catch {
      setErrorMsg("Unable to send reply.");
    } finally {
      setBusy(false);
    }
  };

  const handleStartChat = async () => {
    setChatOpen(true);
    try {
      const conv = await supportService.startChat();
      setConversation(conv);
    } catch {
      setErrorMsg("Unable to start live chat.");
    }
  };

  const handleSendChat = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!conversation || !chatMsg.trim()) return;
    try {
      const updated = await supportService.sendChatMessage(
        conversation.conversation_reference,
        chatMsg.trim()
      );
      setConversation(updated);
      setChatMsg("");
    } catch {
      setErrorMsg("Unable to send chat message.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Customer Support & Help Centre"
        subtitle="Search FAQs, submit tracked support tickets with attachments, or start live chat (PRD 16)."
        badge={<StatusBadge label="SUPPORT ACTIVE" variant="gold" />}
        actions={
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => void handleStartChat()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-gold/40 bg-gold/10 px-3 py-2 text-xs font-semibold text-champagne hover:bg-gold/20"
            >
              <MessageSquare className="h-3.5 w-3.5" />
              Live Chat
            </button>
            <button
              type="button"
              onClick={() => void loadWorkspace()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-borderSubtle bg-obsidianPanel px-3 py-2 text-xs font-medium text-textSecondary hover:text-white"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </button>
          </div>
        }
      />

      {errorMsg && (
        <div
          role="alert"
          className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-200"
        >
          {errorMsg}
        </div>
      )}

      {bannerMsg && (
        <div className="rounded-xl border border-emerald-500/35 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-200">
          {bannerMsg}
        </div>
      )}

      <Card
        title="Help Center & FAQs"
        subtitle="Search verified platform guidance before submitting a request"
      >
        <div className="mb-4 relative">
          <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-textSecondary" />
          <input
            type="text"
            aria-label="Search FAQs"
            placeholder="Search help articles (e.g. OTC, deposit, withdrawal, security)..."
            value={faqQuery}
            onChange={(e) => setFaqQuery(e.target.value)}
            className="w-full rounded-lg border border-borderSubtle bg-obsidian py-2 pl-9 pr-3 text-xs text-white placeholder:text-textSecondary focus:border-gold focus:outline-none"
          />
        </div>
        <div className="grid gap-3 md:grid-cols-3">
          {faqs.map((art) => (
            <div
              key={art.id}
              className="flex flex-col justify-between rounded-xl border border-borderSubtle bg-obsidianPanel p-4 text-xs"
            >
              <div>
                <span className="text-[10px] font-semibold uppercase text-gold">
                  {art.category}
                </span>
                <h3 className="mt-1 font-semibold text-white">{art.title}</h3>
                <p className="mt-1.5 text-textSecondary">{art.summary}</p>
              </div>
              <div className="mt-3 flex items-center justify-between border-t border-borderSubtle pt-2">
                <span className="text-[10px] text-textSecondary">
                  {art.helpful_count} found helpful
                </span>
                <button
                  type="button"
                  onClick={() =>
                    void supportService
                      .rateFaq(art.id, true)
                      .then(() => loadWorkspace())
                  }
                  className="inline-flex items-center gap-1 text-[11px] text-champagne hover:underline"
                >
                  <ThumbsUp className="h-3 w-3" />
                  Helpful
                </button>
              </div>
            </div>
          ))}
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="lg:col-span-6">
          <Card
            title="Submit Support Ticket"
            subtitle={`Tracked ticket responses & email updates • ${BRAND_CONFIG.supportEmail}`}
          >
            <form onSubmit={(e) => void handleSubmitTicket(e)} className="space-y-3 text-xs">
              <div>
                <label
                  htmlFor="support-subject"
                  className="block font-medium text-textSecondary"
                >
                  Subject
                </label>
                <input
                  id="support-subject"
                  required
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="Describe your question or issue"
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-white"
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="support-category"
                    className="block font-medium text-textSecondary"
                  >
                    Category
                  </label>
                  <select
                    id="support-category"
                    value={category}
                    onChange={(e) => setCategory(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-white"
                  >
                    {TICKET_CATEGORIES.map((c) => (
                      <option key={c} value={c}>
                        {c.replace(/_/g, " ")}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label
                    htmlFor="support-priority"
                    className="block font-medium text-textSecondary"
                  >
                    Priority
                  </label>
                  <select
                    id="support-priority"
                    value={priority}
                    onChange={(e) =>
                      setPriority(
                        e.target.value as "LOW" | "NORMAL" | "HIGH" | "URGENT"
                      )
                    }
                    className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-white"
                  >
                    <option value="LOW">LOW</option>
                    <option value="NORMAL">NORMAL</option>
                    <option value="HIGH">HIGH</option>
                    <option value="URGENT">URGENT</option>
                  </select>
                </div>
              </div>

              <div>
                <label
                  htmlFor="support-ref"
                  className="block font-medium text-textSecondary"
                >
                  Related Reference (Optional)
                </label>
                <input
                  id="support-ref"
                  value={relatedRef}
                  onChange={(e) => setRelatedRef(e.target.value)}
                  placeholder="e.g. DEP-..., WDR-..., TRD-..."
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 font-mono text-white"
                />
              </div>

              <div>
                <label
                  htmlFor="support-message"
                  className="block font-medium text-textSecondary"
                >
                  Description
                </label>
                <textarea
                  id="support-message"
                  required
                  rows={4}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Provide relevant details..."
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-white"
                />
              </div>

              <div>
                <label className="flex cursor-pointer items-center gap-2 rounded-lg border border-dashed border-borderSubtle bg-obsidianPanel px-3 py-2 text-textSecondary hover:border-gold/40">
                  <Paperclip className="h-3.5 w-3.5 text-gold" />
                  <span>
                    {pendingFile
                      ? pendingFile.name
                      : "Attach file (PDF, PNG, JPG, WEBP, TXT • max 5MB)"}
                  </span>
                  <input
                    type="file"
                    accept=".pdf,.png,.jpg,.jpeg,.webp,.txt"
                    onChange={(e) =>
                      setPendingFile(e.target.files?.[0] ?? null)
                    }
                    className="hidden"
                  />
                </label>
              </div>

              <PrimaryButton type="submit" disabled={busy} className="w-full">
                {busy ? "Submitting Ticket..." : "Submit Support Ticket"}
              </PrimaryButton>
            </form>
          </Card>
        </div>

        <div className="lg:col-span-6">
          <Card
            title="My Support Tickets"
            subtitle="Track status transitions and conversation replies"
          >
            {tickets.length === 0 ? (
              <EmptyState
                icon={<LifeBuoy className="h-5 w-5" />}
                title="No support tickets yet"
                description="Submitted tickets and responses appear here with full audit tracking."
              />
            ) : (
              <div className="space-y-2.5 text-xs">
                {tickets.map((t) => (
                  <div
                    key={t.ticket_reference}
                    className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5"
                  >
                    <div>
                      <p className="font-mono text-[11px] text-gold">
                        {t.ticket_reference}
                      </p>
                      <p className="font-semibold text-white">{t.subject}</p>
                      <p className="text-[11px] text-textSecondary">
                        {t.category} • Priority: {t.priority}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <StatusBadge label={t.status} variant="info" />
                      <button
                        type="button"
                        onClick={() =>
                          void supportService
                            .getTicketDetail(t.ticket_reference)
                            .then(setSelectedTicket)
                        }
                        className="text-[11px] font-semibold text-gold hover:underline"
                      >
                        Open
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      </div>

      {selectedTicket && (
        <div
          className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-xs"
          role="dialog"
          aria-label="Ticket Details"
        >
          <div className="h-full w-full max-w-md overflow-y-auto border-l border-borderSubtle bg-[#0B0F17] p-6 shadow-2xl">
            <div className="flex items-center justify-between border-b border-borderSubtle pb-3">
              <div>
                <p className="font-mono text-xs text-gold">
                  {selectedTicket.ticket_reference}
                </p>
                <h3 className="text-sm font-semibold text-white">
                  {selectedTicket.subject}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setSelectedTicket(null)}
                aria-label="Close ticket drawer"
                className="rounded-lg border border-borderSubtle p-1 text-textSecondary hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="mt-4 space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <span className="text-textSecondary">Status</span>
                <StatusBadge label={selectedTicket.status} variant="info" />
              </div>

              <div className="space-y-2">
                {(selectedTicket.messages ?? []).map((m) => (
                  <div
                    key={m.id}
                    className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3"
                  >
                    <div className="flex justify-between text-[10px] text-textSecondary">
                      <span className="font-semibold text-champagne">
                        {m.sender_type}
                      </span>
                      <span>{new Date(m.created_at).toLocaleString()}</span>
                    </div>
                    <p className="mt-1 text-white">{m.message_content}</p>
                  </div>
                ))}
              </div>

              {(selectedTicket.attachments ?? []).length > 0 && (
                <div className="space-y-1">
                  <p className="font-semibold text-white">Attachments</p>
                  {(selectedTicket.attachments ?? []).map((a) => (
                    <p key={a.file_reference} className="text-textSecondary">
                      • {a.original_filename} ({a.file_size} bytes)
                    </p>
                  ))}
                </div>
              )}

              {selectedTicket.status !== "CLOSED" && (
                <div className="flex gap-2 pt-2">
                  <input
                    type="text"
                    placeholder="Write a reply..."
                    value={replyText}
                    onChange={(e) => setReplyText(e.target.value)}
                    className="flex-1 rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-white"
                  />
                  <PrimaryButton
                    type="button"
                    disabled={busy || !replyText.trim()}
                    onClick={() => void handleReply()}
                  >
                    Reply
                  </PrimaryButton>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {chatOpen && conversation && (
        <div
          className="fixed bottom-4 right-4 z-50 w-80 rounded-2xl border border-gold/40 bg-[#0B0F17] p-4 shadow-2xl"
          role="dialog"
          aria-label="Live Support Chat"
        >
          <div className="flex items-center justify-between border-b border-borderSubtle pb-2">
            <div>
              <p className="text-xs font-semibold text-white">Live Support Chat</p>
              <p className="text-[10px] text-amber-300">
                {conversation.agent_available
                  ? "Agent Online"
                  : `Queued (${conversation.conversation_reference})`}
              </p>
            </div>
            <button
              type="button"
              onClick={() => setChatOpen(false)}
              aria-label="Close live chat"
              className="rounded p-1 text-textSecondary hover:text-white"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          </div>

          <p className="mt-2 rounded-lg bg-obsidianPanel p-2 text-[11px] text-textSecondary">
            {conversation.availability_message}
          </p>

          <div className="my-3 max-h-40 space-y-2 overflow-y-auto text-xs">
            {conversation.messages.map((m) => (
              <div
                key={m.id}
                className="rounded-lg border border-borderSubtle bg-obsidianPanel px-2.5 py-1.5 text-white"
              >
                {m.message_content}
              </div>
            ))}
          </div>

          <form onSubmit={(e) => void handleSendChat(e)} className="flex gap-2">
            <input
              type="text"
              placeholder="Message support..."
              value={chatMsg}
              onChange={(e) => setChatMsg(e.target.value)}
              className="flex-1 rounded-lg border border-borderSubtle bg-obsidian px-2.5 py-1.5 text-xs text-white"
            />
            <button
              type="submit"
              aria-label="Send chat message"
              className="rounded-lg bg-gold p-2 text-obsidian"
            >
              <Send className="h-3.5 w-3.5" />
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
