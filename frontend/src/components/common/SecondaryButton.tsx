import { Loader2 } from "lucide-react";
import type { ButtonHTMLAttributes, ReactNode } from "react";

interface SecondaryButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  loading?: boolean;
  icon?: ReactNode;
  children: ReactNode;
}

export function SecondaryButton({
  loading = false,
  icon,
  children,
  className = "",
  disabled,
  type = "button",
  ...props
}: SecondaryButtonProps) {
  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={`inline-flex items-center justify-center gap-2 rounded-lg border border-borderSubtle bg-obsidianPanel px-4 py-2 text-xs font-medium text-white transition-all duration-150 hover:border-gold/45 hover:bg-obsidianCard active:scale-[0.98] disabled:cursor-not-allowed disabled:opacity-55 ${className}`}
      {...props}
    >
      {loading ? <Loader2 className="h-3.5 w-3.5 animate-spin text-gold" /> : icon}
      <span>{children}</span>
    </button>
  );
}
