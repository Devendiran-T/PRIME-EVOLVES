import { useCallback, useEffect, useMemo, useState } from "react";
import { Lock, FlaskConical, RefreshCw } from "lucide-react";
import { BalanceCard } from "../../components/common/BalanceCard";
import { Card } from "../../components/common/Card";
import { PageHeader } from "../../components/common/PageHeader";
import { PrimaryButton } from "../../components/common/PrimaryButton";
import { StatusBadge } from "../../components/common/StatusBadge";
import { CurrencySelector } from "../../components/deposits/CurrencySelector";
import { DepositAmountInput } from "../../components/deposits/DepositAmountInput";
import { DepositDetailsDrawer } from "../../components/deposits/DepositDetailsDrawer";
import { DepositHelpPanel } from "../../components/deposits/DepositHelpPanel";
import { DepositHistoryTable } from "../../components/deposits/DepositHistoryTable";
import { DepositSummaryCard } from "../../components/deposits/DepositSummaryCard";
import { PaymentCheckoutRedirect } from "../../components/deposits/PaymentCheckoutRedirect";
import { PaymentMethodSelector } from "../../components/deposits/PaymentMethodSelector";
import { useWallet } from "../../hooks/useWallet";
import {
  depositService,
  type DepositLimits,
  type DepositRecord,
  type PaymentMethod,
  type SandboxFundingWallet,
} from "../../services/depositService";

const FALLBACK_METHODS: PaymentMethod[] = [
  {
    id: 1,
    method_code: "SANDBOX_CARD",
    display_name: "Sandbox Card Checkout (Visa / Mastercard Test)",
    method_type: "CARD",
    provider_code: "SANDBOX_PAY",
    environment: "SANDBOX",
    supported_currencies: ["USD", "EUR", "GBP"],
    min_amount: "10.00",
    max_amount: "10000.00",
    fee_type: "PERCENT",
    fee_value: "0.0000",
    processing_time_label: "Instant (Sandbox)",
    is_enabled: true,
  },
  {
    id: 2,
    method_code: "SANDBOX_BANK",
    display_name: "Sandbox Bank Transfer (SEPA / ACH Test)",
    method_type: "BANK_TRANSFER",
    provider_code: "SANDBOX_PAY",
    environment: "SANDBOX",
    supported_currencies: ["USD", "EUR", "GBP"],
    min_amount: "25.00",
    max_amount: "25000.00",
    fee_type: "FLAT",
    fee_value: "0.0000",
    processing_time_label: "1–2 mins (Sandbox)",
    is_enabled: true,
  },
];

export function DepositPage() {
  const walletHook = useWallet() as ReturnType<typeof useWallet> & {
    balance?: number;
    currency?: string;
  };
  const demoBalance = Number(
    walletHook.summaryQuery?.data?.wallet?.available_balance ??
      walletHook.balance ??
      0
  );
  const demoCurrency =
    walletHook.summaryQuery?.data?.wallet?.currency ??
    walletHook.currency ??
    "USD";

  const [methods, setMethods] = useState<PaymentMethod[]>(FALLBACK_METHODS);
  const [selectedMethodCode, setSelectedMethodCode] = useState<string>("SANDBOX_CARD");
  const [selectedCurrency, setSelectedCurrency] = useState<string>("USD");
  const [amount, setAmount] = useState<string>("250");
  const [limits, setLimits] = useState<DepositLimits | null>(null);
  const [sandboxWallet, setSandboxWallet] = useState<SandboxFundingWallet | null>(null);
  const [history, setHistory] = useState<DepositRecord[]>([]);
  const [activeDeposit, setActiveDeposit] = useState<DepositRecord | null>(null);
  const [inspectedDeposit, setInspectedDeposit] = useState<DepositRecord | null>(null);

  const [loading, setLoading] = useState<boolean>(true);
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [bannerMsg, setBannerMsg] = useState<string | null>(null);

  const realFundingEnabled = Boolean(limits?.production_deposits_enabled);

  const loadDepositWorkspace = useCallback(async () => {
    setLoading(true);
    try {
      const [methodsRes, limitsRes, sbxRes, histRes] = await Promise.all([
        depositService.getPaymentMethods(),
        depositService.getLimits(),
        depositService.getSandboxWallet(),
        depositService.getHistory({ limit: 15, offset: 0 }),
      ]);
      if (methodsRes.length > 0) {
        setMethods(methodsRes);
        setSelectedMethodCode((prev) =>
          methodsRes.some((m) => m.method_code === prev)
            ? prev
            : methodsRes[0].method_code
        );
      }
      setLimits(limitsRes);
      setSandboxWallet(sbxRes);
      setHistory(histRes.items);
      setErrorMsg(null);
    } catch {
      // Keep graceful sandbox preview if API unavailable (e.g. isolated unit test render)
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadDepositWorkspace();
  }, [loadDepositWorkspace]);

  const selectedMethod = useMemo(
    () =>
      methods.find((m) => m.method_code === selectedMethodCode) ?? methods[0],
    [methods, selectedMethodCode]
  );

  useEffect(() => {
    if (
      selectedMethod &&
      !selectedMethod.supported_currencies.includes(selectedCurrency)
    ) {
      setSelectedCurrency(selectedMethod.supported_currencies[0] || "USD");
    }
  }, [selectedMethod, selectedCurrency]);

  const parsedAmount = Number(amount);
  const minAmount = selectedMethod ? Number(selectedMethod.min_amount) : 10;
  const maxAmount = selectedMethod ? Number(selectedMethod.max_amount) : 10000;
  const amountValid =
    Number.isFinite(parsedAmount) &&
    parsedAmount >= minAmount &&
    parsedAmount <= maxAmount;

  const handleStartSandboxDeposit = async () => {
    if (!selectedMethod || !amountValid) {
      setErrorMsg(
        `Enter a valid amount between ${minAmount} and ${maxAmount} ${selectedCurrency}.`
      );
      return;
    }
    setSubmitting(true);
    setErrorMsg(null);
    setBannerMsg(null);
    try {
      const created = await depositService.createDeposit({
        payment_method_code: selectedMethod.method_code,
        amount: parsedAmount,
        currency: selectedCurrency,
        idempotency_key: `ui-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
        return_url: window.location.href,
      });
      setActiveDeposit(created);
      setBannerMsg(
        `Sandbox payment session ${created.provider_session_id} created. Complete simulated checkout below.`
      );
      await loadDepositWorkspace();
    } catch (err: unknown) {
      const detail =
        (err as { response?: { data?: { detail?: string; message?: string } } })
          ?.response?.data?.detail ||
        (err as { response?: { data?: { message?: string } } })?.response?.data
          ?.message ||
        "Unable to initiate sandbox deposit session.";
      setErrorMsg(detail);
    } finally {
      setSubmitting(false);
    }
  };

  const handleSimulateOutcome = async (
    outcome: "SUCCEEDED" | "FAILED" | "EXPIRED" | "CANCELLED"
  ) => {
    if (!activeDeposit) return;
    setSubmitting(true);
    setErrorMsg(null);
    try {
      const ack = await depositService.completeSandboxCheckout(
        activeDeposit.deposit_reference,
        outcome
      );
      const updated = await depositService.getDepositDetail(
        activeDeposit.deposit_reference
      );
      setActiveDeposit(updated);
      setBannerMsg(ack.message);
      await loadDepositWorkspace();
    } catch {
      setErrorMsg("Failed to process sandbox payment verification.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleCancelActiveDeposit = async () => {
    if (!activeDeposit) return;
    setSubmitting(true);
    setErrorMsg(null);
    try {
      const cancelled = await depositService.cancelDeposit(
        activeDeposit.deposit_reference
      );
      setActiveDeposit(cancelled);
      setBannerMsg(`Deposit ${cancelled.deposit_reference} cancelled.`);
      await loadDepositWorkspace();
    } catch {
      setErrorMsg("Unable to cancel deposit session.");
    } finally {
      setSubmitting(false);
    }
  };

  const handleInspectDeposit = async (depositReference: string) => {
    try {
      const detail = await depositService.getDepositDetail(depositReference);
      setInspectedDeposit(detail);
    } catch {
      setErrorMsg("Unable to load deposit details.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Deposit Funds"
        subtitle="Sandbox payment gateway architecture (PRD 12). Production real-money deposits remain disabled."
        actions={
          <div className="flex items-center gap-2">
            <StatusBadge label="SANDBOX MODE ACTIVE" variant="warning" />
            <button
              type="button"
              onClick={() => void loadDepositWorkspace()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-borderSubtle bg-obsidianPanel px-3 py-1.5 text-xs font-medium text-textSecondary hover:text-white"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>
        }
      />

      <DepositHelpPanel />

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

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-7">
          <Card
            title="1. Select Payment Method"
            subtitle="Choose a sandbox test payment channel to configure your deposit."
          >
            <PaymentMethodSelector
              methods={methods}
              selectedMethodCode={selectedMethodCode}
              onSelect={setSelectedMethodCode}
            />
          </Card>

          <Card
            title="2. Deposit Amount & Summary"
            subtitle="Real-money submission remains disabled until authorized. Use Sandbox Checkout to test payment verification."
          >
            <div className="space-y-4">
              <div className="grid gap-4 sm:grid-cols-3">
                <div className="sm:col-span-2">
                  <DepositAmountInput
                    amount={amount}
                    currency={selectedCurrency}
                    minAmount={minAmount}
                    maxAmount={maxAmount}
                    onChange={setAmount}
                  />
                </div>
                <CurrencySelector
                  currencies={selectedMethod?.supported_currencies ?? ["USD"]}
                  value={selectedCurrency}
                  onChange={setSelectedCurrency}
                />
              </div>

              <DepositSummaryCard
                method={selectedMethod}
                amount={parsedAmount}
                currency={selectedCurrency}
              />

              <div className="grid gap-3 sm:grid-cols-2">
                <PrimaryButton
                  type="button"
                  disabled={submitting || !amountValid}
                  onClick={() => void handleStartSandboxDeposit()}
                  icon={<FlaskConical className="h-3.5 w-3.5" />}
                  className="w-full"
                >
                  {submitting ? "Creating Session..." : "Start Sandbox Checkout"}
                </PrimaryButton>

                <PrimaryButton
                  disabled={!realFundingEnabled}
                  icon={<Lock className="h-3.5 w-3.5" />}
                  className="w-full"
                >
                  Deposit Disabled (Demo Mode Active)
                </PrimaryButton>
              </div>
            </div>
          </Card>

          {activeDeposit && (
            <PaymentCheckoutRedirect
              deposit={activeDeposit}
              busy={submitting}
              onSimulateOutcome={(outcome) => void handleSimulateOutcome(outcome)}
              onCancel={() => void handleCancelActiveDeposit()}
            />
          )}
        </div>

        <div className="space-y-6 lg:col-span-5">
          <BalanceCard
            label="Sandbox Funding Wallet"
            amount={Number(sandboxWallet?.available_balance ?? 0).toLocaleString(
              undefined,
              {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              }
            )}
            currency={sandboxWallet?.currency ?? "USD"}
            mode="SANDBOX"
            subtitle={
              limits
                ? `24h usage: $${Number(limits.daily_used).toFixed(2)} / $${Number(limits.daily_limit).toLocaleString()} • KYC: ${limits.kyc_status}`
                : "Verified sandbox deposits credit here, strictly separate from Demo."
            }
          />

          <BalanceCard
            label="Available Demo Balance"
            amount={demoBalance.toLocaleString(undefined, {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            })}
            currency={demoCurrency}
            mode="DEMO"
            subtitle="Virtual trading funds remain isolated from gateway deposits."
          />

          <Card
            title="Deposit History & Receipts"
            subtitle="Verified sandbox deposit requests and status transitions"
          >
            <DepositHistoryTable
              deposits={history}
              onSelectDeposit={(ref) => void handleInspectDeposit(ref)}
            />
          </Card>
        </div>
      </div>

      <DepositDetailsDrawer
        deposit={inspectedDeposit}
        onClose={() => setInspectedDeposit(null)}
      />
    </div>
  );
}
