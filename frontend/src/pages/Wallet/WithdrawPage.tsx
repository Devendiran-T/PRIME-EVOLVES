import { useCallback, useEffect, useMemo, useState } from "react";
import { FlaskConical, Lock, RefreshCw, ShieldAlert } from "lucide-react";
import { Link } from "react-router-dom";
import { BalanceCard } from "../../components/common/BalanceCard";
import { Card } from "../../components/common/Card";
import { PageHeader } from "../../components/common/PageHeader";
import { PrimaryButton } from "../../components/common/PrimaryButton";
import { StatusBadge } from "../../components/common/StatusBadge";
import { AddPayoutDestinationModal } from "../../components/withdrawals/AddPayoutDestinationModal";
import { PayoutDestinationSelector } from "../../components/withdrawals/PayoutDestinationSelector";
import { WithdrawalAmountInput } from "../../components/withdrawals/WithdrawalAmountInput";
import { WithdrawalBalanceCard } from "../../components/withdrawals/WithdrawalBalanceCard";
import { WithdrawalConfirmationModal } from "../../components/withdrawals/WithdrawalConfirmationModal";
import { WithdrawalDetailsDrawer } from "../../components/withdrawals/WithdrawalDetailsDrawer";
import { WithdrawalHistoryTable } from "../../components/withdrawals/WithdrawalHistoryTable";
import { WithdrawalMethodSelector } from "../../components/withdrawals/WithdrawalMethodSelector";
import { WithdrawalSummaryCard } from "../../components/withdrawals/WithdrawalSummaryCard";
import { ROUTES } from "../../constants/routes";
import { useWallet } from "../../hooks/useWallet";
import {
  withdrawalService,
  type PayoutDestination,
  type PayoutMethod,
  type WithdrawalOverview,
  type WithdrawalRecord,
} from "../../services/withdrawalService";

const FALLBACK_METHODS: PayoutMethod[] = [
  {
    id: 1,
    method_code: "SANDBOX_BANK_PAYOUT",
    method_name: "Sandbox Bank Transfer (ACH / SEPA Test)",
    category: "BANK_TRANSFER",
    provider_code: "SANDBOX_PAY",
    environment: "SANDBOX",
    supported_currencies: ["USD", "EUR", "GBP"],
    minimum_amount: "20.00",
    maximum_amount: "10000.00",
    fee_configuration: { type: "FLAT", value: "2.00" },
    processing_time: "1–2 mins (Sandbox)",
    verification_required: true,
    is_enabled: true,
  },
];

export function WithdrawPage() {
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

  const [overview, setOverview] = useState<WithdrawalOverview | null>(null);
  const [methods, setMethods] = useState<PayoutMethod[]>(FALLBACK_METHODS);
  const [destinations, setDestinations] = useState<PayoutDestination[]>([]);
  const [history, setHistory] = useState<WithdrawalRecord[]>([]);

  const [selectedMethodCode, setSelectedMethodCode] = useState<string>(
    "SANDBOX_BANK_PAYOUT"
  );
  const [selectedCurrency, setSelectedCurrency] = useState<string>("USD");
  const [selectedDestinationId, setSelectedDestinationId] = useState<number | null>(
    null
  );
  const [amount, setAmount] = useState<string>("50");
  const [statusFilter, setStatusFilter] = useState<string>("");

  const [addDestOpen, setAddDestOpen] = useState(false);
  const [confirmOpen, setConfirmOpen] = useState(false);
  const [inspected, setInspected] = useState<WithdrawalRecord | null>(null);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [bannerMsg, setBannerMsg] = useState<string | null>(null);

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    try {
      const [ov, mList, dList, hRes] = await Promise.all([
        withdrawalService.getOverview(),
        withdrawalService.getMethods(),
        withdrawalService.getDestinations(),
        withdrawalService.getHistory({
          status: statusFilter || undefined,
          limit: 20,
          offset: 0,
        }),
      ]);
      setOverview(ov);
      if (mList.length > 0) {
        setMethods(mList);
        setSelectedMethodCode((prev) =>
          mList.some((m) => m.method_code === prev) ? prev : mList[0].method_code
        );
      }
      setDestinations(dList);
      setHistory(hRes.items);
      setErrorMsg(null);
    } catch {
      // Keep graceful sandbox fallback for isolated unit tests
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  const selectedMethod = useMemo(
    () =>
      methods.find((m) => m.method_code === selectedMethodCode) ?? methods[0],
    [methods, selectedMethodCode]
  );

  const methodDestinations = useMemo(
    () =>
      destinations.filter(
        (d) => !selectedMethod || d.method_code === selectedMethod.method_code
      ),
    [destinations, selectedMethod]
  );

  useEffect(() => {
    if (
      selectedMethod &&
      !selectedMethod.supported_currencies.includes(selectedCurrency)
    ) {
      setSelectedCurrency(selectedMethod.supported_currencies[0] || "USD");
    }
  }, [selectedMethod, selectedCurrency]);

  useEffect(() => {
    if (methodDestinations.length === 0) {
      setSelectedDestinationId(null);
      return;
    }
    if (!methodDestinations.some((d) => d.id === selectedDestinationId)) {
      const def =
        methodDestinations.find((d) => d.is_default) ?? methodDestinations[0];
      setSelectedDestinationId(def.id);
    }
  }, [methodDestinations, selectedDestinationId]);

  const selectedDestination = useMemo(
    () => methodDestinations.find((d) => d.id === selectedDestinationId),
    [methodDestinations, selectedDestinationId]
  );

  const eligibleBalance = Number(overview?.eligible_balance ?? 0);
  const minAmount = Number(selectedMethod?.minimum_amount ?? 10);
  const maxAmount = Number(selectedMethod?.maximum_amount ?? 10000);
  const parsedAmount = Number(amount);

  const feeAmount = useMemo(() => {
    if (!selectedMethod || !Number.isFinite(parsedAmount) || parsedAmount <= 0) {
      return 0;
    }
    const cfg = selectedMethod.fee_configuration || {};
    const val = Number(cfg.value ?? 0);
    return cfg.type === "PERCENT" ? (parsedAmount * val) / 100 : val;
  }, [selectedMethod, parsedAmount]);

  const finalPayout = Math.max(0, parsedAmount - feeAmount);

  const canSubmitSandbox =
    Boolean(selectedMethod) &&
    Boolean(selectedDestination) &&
    selectedDestination?.verification_status === "VERIFIED" &&
    Number.isFinite(parsedAmount) &&
    parsedAmount >= minAmount &&
    parsedAmount <= maxAmount &&
    parsedAmount <= eligibleBalance &&
    finalPayout > 0;

  const extractError = (err: unknown, fallback: string) =>
    (err as { response?: { data?: { detail?: string; message?: string } } })
      ?.response?.data?.detail ||
    (err as { response?: { data?: { message?: string } } })?.response?.data
      ?.message ||
    fallback;

  const handleAddDestination = async (payload: {
    method_code: string;
    account_holder_name: string;
    currency: string;
    country: string;
    details: Record<string, string>;
    set_as_default: boolean;
  }) => {
    setBusy(true);
    setErrorMsg(null);
    try {
      const created = await withdrawalService.addDestination(payload);
      setAddDestOpen(false);
      setSelectedDestinationId(created.id);
      setBannerMsg(
        `Added ${created.masked_destination}. Click Verify Sandbox to authorize payouts.`
      );
      await loadWorkspace();
    } catch (err) {
      setErrorMsg(extractError(err, "Failed to add payout destination."));
    } finally {
      setBusy(false);
    }
  };

  const handleVerifyDestination = async (id: number) => {
    setBusy(true);
    setErrorMsg(null);
    try {
      const verified = await withdrawalService.verifyDestination(id, false);
      setBannerMsg(
        `${verified.masked_destination} status: ${verified.verification_status}.`
      );
      await loadWorkspace();
    } catch (err) {
      setErrorMsg(extractError(err, "Destination verification failed."));
    } finally {
      setBusy(false);
    }
  };

  const handleDeleteDestination = async (id: number) => {
    setBusy(true);
    setErrorMsg(null);
    try {
      await withdrawalService.deleteDestination(id);
      setBannerMsg("Payout destination removed.");
      await loadWorkspace();
    } catch (err) {
      setErrorMsg(extractError(err, "Cannot remove payout destination."));
    } finally {
      setBusy(false);
    }
  };

  const handleConfirmWithdrawal = async () => {
    if (!selectedMethod || !selectedDestination) return;
    setBusy(true);
    setErrorMsg(null);
    try {
      const created = await withdrawalService.createWithdrawal({
        method_code: selectedMethod.method_code,
        payout_destination_id: selectedDestination.id,
        amount: parsedAmount,
        currency: selectedCurrency,
        idempotency_key: `wdr-ui-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`,
      });
      setConfirmOpen(false);
      setBannerMsg(
        `Withdrawal ${created.withdrawal_reference} submitted (${created.status}). Funds reserved atomically.`
      );
      const detail = await withdrawalService.getDetail(created.withdrawal_reference);
      setInspected(detail);
      await loadWorkspace();
    } catch (err) {
      setConfirmOpen(false);
      setErrorMsg(extractError(err, "Failed to create withdrawal request."));
    } finally {
      setBusy(false);
    }
  };

  const handleInspectWithdrawal = async (withdrawalReference: string) => {
    try {
      const detail = await withdrawalService.getDetail(withdrawalReference);
      setInspected(detail);
    } catch {
      setErrorMsg("Unable to load withdrawal details.");
    }
  };

  const handleSimulateOutcome = async (
    withdrawalReference: string,
    outcome: "COMPLETED" | "FAILED" | "REJECTED"
  ) => {
    setBusy(true);
    setErrorMsg(null);
    try {
      const ack = await withdrawalService.simulateSandboxPayout(
        withdrawalReference,
        outcome
      );
      const detail = await withdrawalService.getDetail(withdrawalReference);
      setInspected(detail);
      setBannerMsg(ack.message);
      await loadWorkspace();
    } catch (err) {
      setErrorMsg(extractError(err, "Failed to simulate payout webhook."));
    } finally {
      setBusy(false);
    }
  };

  const handleCancelWithdrawal = async (withdrawalReference: string) => {
    setBusy(true);
    setErrorMsg(null);
    try {
      await withdrawalService.cancelWithdrawal(withdrawalReference);
      const detail = await withdrawalService.getDetail(withdrawalReference);
      setInspected(detail);
      setBannerMsg(`Withdrawal ${withdrawalReference} cancelled and funds released.`);
      await loadWorkspace();
    } catch (err) {
      setErrorMsg(extractError(err, "Unable to cancel withdrawal."));
    } finally {
      setBusy(false);
    }
  };

  const realPayoutsEnabled = Boolean(overview?.production_withdrawals_enabled);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Withdraw Funds"
        subtitle="Sandbox payout management, encrypted destinations, and atomic ledger reservations (PRD 13)."
        badge={<StatusBadge label="SANDBOX PAYOUT MODE" variant="warning" />}
        actions={
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => void loadWorkspace()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-borderSubtle bg-obsidianPanel px-3 py-2 text-xs font-medium text-textSecondary hover:text-white"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
            <Link
              to={ROUTES.WALLET}
              className="rounded-lg border border-borderSubtle bg-obsidianPanel px-3.5 py-2 text-xs font-medium text-white hover:border-gold/40"
            >
              Back to Wallet
            </Link>
          </div>
        }
      />

      <div
        role="status"
        className="flex items-start gap-3 rounded-xl border border-amber-500/35 bg-amber-500/10 p-4 text-xs text-amber-200"
      >
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
        <div>
          <p className="font-semibold text-white">
            Production real-money payouts remain disabled
          </p>
          <p className="mt-0.5 text-amber-100/80">
            Virtual Demo funds cannot be withdrawn. Sandbox withdrawals reserve and settle
            funds exclusively against your isolated Sandbox Funding Wallet.
          </p>
        </div>
      </div>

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
            title="1. Select Payout Method"
            subtitle="Choose a configured sandbox payout channel."
          >
            <WithdrawalMethodSelector
              methods={methods}
              selectedMethodCode={selectedMethodCode}
              onSelect={setSelectedMethodCode}
            />
          </Card>

          <Card
            title="2. Payout Destination & Amount"
            subtitle="Encrypted at rest, masked on display, and verified before payout."
          >
            <div className="space-y-5">
              <PayoutDestinationSelector
                destinations={methodDestinations}
                selectedDestinationId={selectedDestinationId}
                onSelect={setSelectedDestinationId}
                onAddNew={() => setAddDestOpen(true)}
                onVerify={(id) => void handleVerifyDestination(id)}
                onDelete={(id) => void handleDeleteDestination(id)}
                busy={busy}
              />

              <div className="grid gap-4 sm:grid-cols-3">
                <div className="sm:col-span-2">
                  <WithdrawalAmountInput
                    amount={amount}
                    currency={selectedCurrency}
                    minAmount={minAmount}
                    maxAmount={maxAmount}
                    eligibleBalance={eligibleBalance}
                    onChange={setAmount}
                  />
                </div>
                <div>
                  <label
                    htmlFor="withdraw-currency"
                    className="block text-xs font-medium text-textSecondary"
                  >
                    Currency
                  </label>
                  <select
                    id="withdraw-currency"
                    value={selectedCurrency}
                    onChange={(e) => setSelectedCurrency(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold focus:outline-none"
                  >
                    {(selectedMethod?.supported_currencies ?? ["USD"]).map((ccy) => (
                      <option key={ccy} value={ccy}>
                        {ccy}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <WithdrawalSummaryCard
                method={selectedMethod}
                destination={selectedDestination}
                amount={parsedAmount}
                currency={selectedCurrency}
              />

              <div className="grid gap-3 sm:grid-cols-2">
                <PrimaryButton
                  type="button"
                  disabled={busy || !canSubmitSandbox}
                  onClick={() => setConfirmOpen(true)}
                  icon={<FlaskConical className="h-3.5 w-3.5" />}
                  className="w-full"
                >
                  Continue to Confirmation
                </PrimaryButton>

                <PrimaryButton
                  disabled={!realPayoutsEnabled}
                  icon={<Lock className="h-3.5 w-3.5" />}
                  className="w-full"
                >
                  Withdrawal Disabled (Demo Mode Active)
                </PrimaryButton>
              </div>
            </div>
          </Card>
        </div>

        <div className="space-y-6 lg:col-span-5">
          <WithdrawalBalanceCard overview={overview} />

          <BalanceCard
            label="Available Demo Balance"
            amount={demoBalance.toLocaleString(undefined, {
              minimumFractionDigits: 2,
              maximumFractionDigits: 2,
            })}
            currency={demoCurrency}
            mode="DEMO"
            subtitle="Virtual trading funds cannot be withdrawn and stay strictly isolated."
          />

          <Card
            title="Limits & Compliance Information"
            subtitle="Live configuration from backend policy"
          >
            <div className="space-y-2 text-xs">
              <div className="flex justify-between">
                <span className="text-textSecondary">Method Limits</span>
                <span className="font-mono text-white">
                  ${minAmount.toLocaleString()} – ${maxAmount.toLocaleString()}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-textSecondary">24h Limit Remaining</span>
                <span className="font-mono text-white">
                  ${Number(overview?.daily_remaining ?? 10000).toLocaleString()}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-textSecondary">30d Limit Remaining</span>
                <span className="font-mono text-white">
                  ${Number(overview?.monthly_remaining ?? 50000).toLocaleString()}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-textSecondary">KYC Verification</span>
                <span className="font-semibold text-champagne">
                  {overview?.kyc_status ?? "INCOMPLETE"}
                </span>
              </div>
            </div>
          </Card>

          <Card
            title="Withdrawal History"
            subtitle="Filterable audit log and payout receipts"
          >
            <WithdrawalHistoryTable
              withdrawals={history}
              statusFilter={statusFilter}
              onFilterChange={setStatusFilter}
              onInspect={(ref) => void handleInspectWithdrawal(ref)}
            />
          </Card>
        </div>
      </div>

      <AddPayoutDestinationModal
        open={addDestOpen}
        method={selectedMethod}
        currency={selectedCurrency}
        busy={busy}
        onClose={() => setAddDestOpen(false)}
        onSubmit={(payload) => void handleAddDestination(payload)}
      />

      <WithdrawalConfirmationModal
        open={confirmOpen}
        amount={Number.isFinite(parsedAmount) ? parsedAmount : 0}
        fee={feeAmount}
        finalPayout={finalPayout}
        currency={selectedCurrency}
        methodName={selectedMethod?.method_name ?? ""}
        maskedDestination={selectedDestination?.masked_destination ?? ""}
        processingTime={selectedMethod?.processing_time ?? ""}
        busy={busy}
        onCancel={() => setConfirmOpen(false)}
        onConfirm={() => void handleConfirmWithdrawal()}
      />

      <WithdrawalDetailsDrawer
        withdrawal={inspected}
        busy={busy}
        onClose={() => setInspected(null)}
        onSimulateOutcome={(ref, outcome) => void handleSimulateOutcome(ref, outcome)}
        onCancel={(ref) => void handleCancelWithdrawal(ref)}
      />
    </div>
  );
}
