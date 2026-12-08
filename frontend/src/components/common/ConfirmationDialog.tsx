import { AlertTriangle } from "lucide-react";
import { Modal } from "./Modal";
import { PrimaryButton } from "./PrimaryButton";
import { SecondaryButton } from "./SecondaryButton";

interface ConfirmationDialogProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  cancelLabel?: string;
  isLoading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export function ConfirmationDialog({
  open,
  title,
  description,
  confirmLabel = "Confirm",
  cancelLabel = "Cancel",
  isLoading = false,
  onConfirm,
  onCancel,
}: ConfirmationDialogProps) {
  return (
    <Modal
      open={open}
      onClose={onCancel}
      title={title}
      maxWidthClass="max-w-md"
      footer={
        <>
          <SecondaryButton onClick={onCancel} disabled={isLoading}>
            {cancelLabel}
          </SecondaryButton>
          <PrimaryButton onClick={onConfirm} loading={isLoading}>
            {confirmLabel}
          </PrimaryButton>
        </>
      }
    >
      <div className="flex items-start gap-3">
        <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl border border-gold/30 bg-gold/10 text-gold">
          <AlertTriangle className="h-4 w-4" />
        </div>
        <p className="text-xs leading-relaxed text-zinc-300">{description}</p>
      </div>
    </Modal>
  );
}
