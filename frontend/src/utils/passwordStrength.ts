export type PasswordStrengthLabel = "Weak" | "Medium" | "Strong";

export interface PasswordRuleCheck {
  id: string;
  label: string;
  met: boolean;
}

export interface PasswordEvaluation {
  rules: PasswordRuleCheck[];
  score: number;
  strength: PasswordStrengthLabel;
  isValid: boolean;
}

export function evaluatePassword(password: string): PasswordEvaluation {
  const rules: PasswordRuleCheck[] = [
    { id: "length", label: "At least 8 characters", met: password.length >= 8 },
    { id: "upper", label: "One uppercase letter (A-Z)", met: /[A-Z]/.test(password) },
    { id: "lower", label: "One lowercase letter (a-z)", met: /[a-z]/.test(password) },
    { id: "number", label: "One number (0-9)", met: /\d/.test(password) },
    {
      id: "special",
      label: "One special character (!@#$...)",
      met: /[^A-Za-z0-9]/.test(password),
    },
  ];

  const metCount = rules.filter((r) => r.met).length;
  const isValid = metCount === rules.length;
  let strength: PasswordStrengthLabel = "Weak";
  if (isValid && password.length >= 12) {
    strength = "Strong";
  } else if (isValid || metCount >= 4) {
    strength = isValid ? "Strong" : "Medium";
  }

  return {
    rules,
    score: metCount,
    strength,
    isValid,
  };
}
