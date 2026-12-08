import { useState } from "react";
import { X } from "lucide-react";
import { PrimaryButton } from "../common/PrimaryButton";
import type { PayoutMethod } from "../../services/withdrawalService";

interface AddPayoutDestinationModalProps {
  open: boolean;
  method: PayoutMethod | undefined;
  currency: string;
  busy: boolean;
  onClose: () => void;
  onSubmit: (payload: {
    method_code: string;
    account_holder_name: string;
    currency: string;
    country: string;
    details: Record<string, string>;
    set_as_default: boolean;
  }) => void;
}

export function AddPayoutDestinationModal({
  open,
  method,
  currency,
  busy,
  onClose,
  onSubmit,
}: AddPayoutDestinationModalProps) {
  const [holderName, setHolderName] = useState("");
  const [country, setCountry] = useState("US");
  const [bankName, setBankName] = useState("");
  const [accountNumber, setAccountNumber] = useState("");
  const [confirmAccountNumber, setConfirmAccountNumber] = useState("");
  const [routingCode, setRoutingCode] = useState("");
  const [upiId, setUpiId] = useState("");
  const [walletIdentifier, setWalletIdentifier] = useState("");
  const [setDefault, setSetDefault] = useState(true);

  if (!open || !method) return null;

  const isBank =
    method.category === "BANK_TRANSFER" ||
    method.category === "INTERNATIONAL_BANK";
  const isUpi = method.category === "UPI";

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const details: Record<string, string> = isBank
      ? {
          bank_name: bankName,
          account_number: accountNumber,
          confirm_account_number: confirmAccountNumber,
          routing_code: routingCode,
        }
      : isUpi
        ? { upi_id: upiId }
        : { wallet_identifier: walletIdentifier };

    onSubmit({
      method_code: method.method_code,
      account_holder_name: holderName,
      currency,
      country,
      details,
      set_as_default: setDefault,
    });
  };

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-xs"
      role="dialog"
      aria-label="Add Payout Destination"
    >
      <div className="w-full max-w-md rounded-2xl border border-borderSubtle bg-[#0B0F17] p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-borderSubtle pb-3">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-gold">
              New Sandbox Payout Destination
            </p>
            <h3 className="text-sm font-semibold text-white">
              {method.method_name}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close add destination modal"
            className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-3 text-xs">
          <div>
            <label
              htmlFor="dest-holder-name"
              className="block font-medium text-textSecondary"
            >
              Account Holder Name
            </label>
            <input
              id="dest-holder-name"
              required
              value={holderName}
              onChange={(e) => setHolderName(e.target.value)}
              placeholder="e.g. Jane Doe"
              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-white"
            />
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label
                htmlFor="dest-country"
                className="block font-medium text-textSecondary"
              >
                Country
              </label>
              <input
                id="dest-country"
                required
                value={country}
                onChange={(e) => setCountry(e.target.value)}
                className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-white"
              />
            </div>
            <div>
              <label className="block font-medium text-textSecondary">
                Currency
              </label>
              <input
                disabled
                value={currency}
                className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidianPanel px-3 py-2 text-textSecondary"
              />
            </div>
          </div>

          {isBank && (
            <>
              <div>
                <label
                  htmlFor="dest-bank-name"
                  className="block font-medium text-textSecondary"
                >
                  Bank Name
                </label>
                <input
                  id="dest-bank-name"
                  required
                  value={bankName}
                  onChange={(e) => setBankName(e.target.value)}
                  placeholder="Prime Test Bank"
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-white"
                />
              </div>
              <div>
                <label
                  htmlFor="dest-acct-number"
                  className="block font-medium text-textSecondary"
                >
                  Account Number (Test Only)
                </label>
                <input
                  id="dest-acct-number"
                  required
                  minLength={6}
                  value={accountNumber}
                  onChange={(e) => setAccountNumber(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 font-mono text-white"
                />
              </div>
              <div>
                <label
                  htmlFor="dest-confirm-acct"
                  className="block font-medium text-textSecondary"
                >
                  Confirm Account Number
                </label>
                <input
                  id="dest-confirm-acct"
                  required
                  minLength={6}
                  value={confirmAccountNumber}
                  onChange={(e) => setConfirmAccountNumber(e.target.value)}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 font-mono text-white"
                />
              </div>
              <div>
                <label
                  htmlFor="dest-routing"
                  className="block font-medium text-textSecondary"
                >
                  IFSC / Routing / SWIFT Code
                </label>
                <input
                  id="dest-routing"
                  required
                  value={routingCode}
                  onChange={(e) => setRoutingCode(e.target.value)}
                  placeholder="PRME0001"
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 font-mono text-white"
                />
              </div>
            </>
          )}

          {isUpi && (
            <div>
              <label
                htmlFor="dest-upi-id"
                className="block font-medium text-textSecondary"
              >
                UPI ID (VPA)
              </label>
              <input
                id="dest-upi-id"
                required
                value={upiId}
                onChange={(e) => setUpiId(e.target.value)}
                placeholder="name@okbank"
                className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 font-mono text-white"
              />
            </div>
          )}

          {!isBank && !isUpi && (
            <div>
              <label
                htmlFor="dest-wallet-id"
                className="block font-medium text-textSecondary"
              >
                Digital Wallet Identifier / Email
              </label>
              <input
                id="dest-wallet-id"
                required
                minLength={4}
                value={walletIdentifier}
                onChange={(e) => setWalletIdentifier(e.target.value)}
                placeholder="sandbox-wallet@example.com"
                className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-white"
              />
            </div>
          )}

          <label className="flex items-center gap-2 text-textSecondary">
            <input
              type="checkbox"
              checked={setDefault}
              onChange={(e) => setSetDefault(e.target.checked)}
              className="rounded border-borderSubtle bg-obsidian"
            />
            <span>Set as default payout destination</span>
          </label>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-borderSubtle px-3 py-2 text-xs text-textSecondary hover:text-white"
            >
              Cancel
            </button>
            <PrimaryButton type="submit" disabled={busy}>
              {busy ? "Saving..." : "Save Destination"}
            </PrimaryButton>
          </div>
        </form>
      </div>
    </div>
  );
}
