import { useRef, type ClipboardEvent, type KeyboardEvent } from "react";

interface OtpCodeInputProps {
  value: string;
  onChange: (code: string) => void;
  disabled?: boolean;
}

export function OtpCodeInput({
  value,
  onChange,
  disabled = false,
}: OtpCodeInputProps) {
  const inputRefs = useRef<Array<HTMLInputElement | null>>([]);
  const digits = Array.from({ length: 6 }, (_, i) => value[i] ?? "");

  const updateDigit = (index: number, char: string) => {
    const clean = char.replace(/\D/g, "");
    const next = [...digits];
    if (!clean) {
      next[index] = "";
      onChange(next.join(""));
      return;
    }

    if (clean.length > 1) {
      const pasted = clean.slice(0, 6).split("");
      for (let i = 0; i < 6; i += 1) {
        next[i] = pasted[i] ?? "";
      }
      onChange(next.join(""));
      const focusIdx = Math.min(5, pasted.length);
      inputRefs.current[focusIdx]?.focus();
      return;
    }

    next[index] = clean;
    onChange(next.join(""));
    if (index < 5) {
      inputRefs.current[index + 1]?.focus();
    }
  };

  const handleKeyDown = (index: number, e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Backspace") {
      if (!digits[index] && index > 0) {
        e.preventDefault();
        const next = [...digits];
        next[index - 1] = "";
        onChange(next.join(""));
        inputRefs.current[index - 1]?.focus();
      }
    } else if (e.key === "ArrowLeft" && index > 0) {
      e.preventDefault();
      inputRefs.current[index - 1]?.focus();
    } else if (e.key === "ArrowRight" && index < 5) {
      e.preventDefault();
      inputRefs.current[index + 1]?.focus();
    }
  };

  const handlePaste = (e: ClipboardEvent<HTMLInputElement>) => {
    const pasted = e.clipboardData.getData("text").replace(/\D/g, "").slice(0, 6);
    if (!pasted) return;
    e.preventDefault();
    onChange(pasted);
    const focusIdx = Math.min(5, pasted.length);
    inputRefs.current[focusIdx]?.focus();
  };

  return (
    <div
      role="group"
      aria-label="6-digit verification code"
      className="grid grid-cols-6 gap-2 sm:gap-2.5"
    >
      {digits.map((digit, index) => (
        <input
          key={index}
          ref={(el) => {
            inputRefs.current[index] = el;
          }}
          type="text"
          inputMode="numeric"
          autoComplete={index === 0 ? "one-time-code" : "off"}
          aria-label={`OTP digit ${index + 1}`}
          maxLength={6}
          disabled={disabled}
          value={digit}
          onChange={(e) => updateDigit(index, e.target.value)}
          onKeyDown={(e) => handleKeyDown(index, e)}
          onPaste={handlePaste}
          className="h-12 w-full rounded-xl border border-borderSubtle bg-obsidian text-center font-mono text-lg font-bold text-white transition focus:border-gold focus:outline-none focus:ring-1 focus:ring-gold/50 disabled:opacity-50"
        />
      ))}
    </div>
  );
}
