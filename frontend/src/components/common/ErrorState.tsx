import { AlertTriangle, RefreshCw } from "lucide-react";
import { SecondaryButton } from "./SecondaryButton";

interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
}

export function ErrorState({
  title = "Unable to load data",
  message,
  onRetry,
}: ErrorStateProps) {
  return (
    <div
      role="alert"
      className="flex flex-col items-start justify-between gap-3 rounded-xl border border-[#F05D5E]/35 bg-[#F05D5E]/10 p-4 sm:flex-row sm:items-center"
    >
      <div className="flex items-start gap-3">
        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-[#F05D5E]" />
        <div>
          <p className="text-sm font-semibold text-white">{title}</p>
          <p className="mt-0.5 text-xs text-rose-200/90">{message}</p>
        </div>
      </div>
      {onRetry && (
        <SecondaryButton
          onClick={onRetry}
          icon={<RefreshCw className="h-3.5 w-3.5" />}
        >
          Retry
        </SecondaryButton>
      )}
    </div>
  );
}
