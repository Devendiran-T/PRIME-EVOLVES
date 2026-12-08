import { Check, Circle } from "lucide-react";
import { evaluatePassword } from "../../utils/passwordStrength";

interface PasswordStrengthMeterProps {
  password: string;
}

export function PasswordStrengthMeter({ password }: PasswordStrengthMeterProps) {
  const { rules, score, strength } = evaluatePassword(password);

  const barColors =
    strength === "Strong"
      ? "bg-[#20C997]"
      : strength === "Medium"
      ? "bg-[#D6A94F]"
      : "bg-[#F05D5E]";

  const textColor =
    strength === "Strong"
      ? "text-[#20C997]"
      : strength === "Medium"
      ? "text-champagne"
      : "text-[#F05D5E]";

  return (
    <div className="mt-2 space-y-2 rounded-lg border border-borderSubtle bg-obsidianPanel p-3">
      <div className="flex items-center justify-between text-[11px]">
        <span className="text-textSecondary">Password strength</span>
        <span className={`font-semibold ${textColor}`}>{strength}</span>
      </div>

      <div className="grid grid-cols-5 gap-1">
        {Array.from({ length: 5 }).map((_, idx) => (
          <div
            key={idx}
            className={`h-1.5 rounded-full transition-colors ${
              idx < score ? barColors : "bg-borderSubtle"
            }`}
          />
        ))}
      </div>

      <ul className="grid gap-1 pt-1 sm:grid-cols-2">
        {rules.map((rule) => (
          <li
            key={rule.id}
            className={`flex items-center gap-1.5 text-[11px] ${
              rule.met ? "text-[#20C997]" : "text-textSecondary"
            }`}
          >
            {rule.met ? (
              <Check className="h-3 w-3 shrink-0" />
            ) : (
              <Circle className="h-2.5 w-2.5 shrink-0 opacity-50" />
            )}
            <span>{rule.label}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}
