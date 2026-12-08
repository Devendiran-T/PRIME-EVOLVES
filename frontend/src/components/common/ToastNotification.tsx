import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { AlertTriangle, CheckCircle2, Info, X, XCircle } from "lucide-react";
import { useToastStore, type ToastTone } from "../../stores/useToastStore";

const TONE_STYLES: Record<
  ToastTone,
  { border: string; icon: typeof Info; iconClass: string }
> = {
  info: {
    border: "border-gold/30 bg-obsidianPanel",
    icon: Info,
    iconClass: "text-champagne",
  },
  success: {
    border: "border-[#20C997]/40 bg-obsidianPanel",
    icon: CheckCircle2,
    iconClass: "text-[#20C997]",
  },
  warning: {
    border: "border-amber-500/40 bg-obsidianPanel",
    icon: AlertTriangle,
    iconClass: "text-amber-300",
  },
  error: {
    border: "border-[#F05D5E]/40 bg-obsidianPanel",
    icon: XCircle,
    iconClass: "text-[#F05D5E]",
  },
};

export function ToastNotificationViewport() {
  const prefersReducedMotion = useReducedMotion();
  const { toasts, dismissToast } = useToastStore();

  return (
    <div
      aria-live="polite"
      className="pointer-events-none fixed bottom-20 right-4 z-50 flex w-full max-w-sm flex-col gap-2 lg:bottom-4"
    >
      <AnimatePresence>
        {toasts.map((toast) => {
          const style = TONE_STYLES[toast.tone];
          const Icon = style.icon;
          return (
            <motion.div
              key={toast.id}
              initial={prefersReducedMotion ? false : { opacity: 0, y: 12, scale: 0.96 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={prefersReducedMotion ? undefined : { opacity: 0, y: 8, scale: 0.96 }}
              transition={{ duration: 0.2 }}
              className={`pointer-events-auto flex items-start gap-3 rounded-xl border p-3.5 shadow-2xl ${style.border}`}
            >
              <Icon className={`mt-0.5 h-4 w-4 shrink-0 ${style.iconClass}`} />
              <div className="min-w-0 flex-1">
                <p className="text-xs font-semibold text-white">{toast.title}</p>
                {toast.message && (
                  <p className="mt-0.5 text-[11px] text-textSecondary">
                    {toast.message}
                  </p>
                )}
              </div>
              <button
                type="button"
                aria-label="Dismiss notification"
                onClick={() => dismissToast(toast.id)}
                className="rounded p-0.5 text-textSecondary hover:bg-obsidianCard hover:text-white"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            </motion.div>
          );
        })}
      </AnimatePresence>
    </div>
  );
}
