import { AnimatePresence, motion, useReducedMotion } from "framer-motion";
import { Minus, Plus } from "lucide-react";
import { useEffect, useState } from "react";
import { tradeService } from "../../../services/tradeService";
import { useTerminalStore } from "../stores/useTerminalStore";

interface ExpirySelectorProps {
  supportedOptions: number[];
  value: number;
  disabled?: boolean;
  onChange: (seconds: number) => void;
}

const STANDARD_EXPIRIES = [30, 60, 120, 180, 300, 600, 900, 1800];

export function formatExpiryLabel(seconds: number): string {
  if (seconds < 60) return `${seconds}s`;
  const mins = Math.floor(seconds / 60);
  const rem = seconds % 60;
  return rem === 0 ? `${mins}m` : `${mins}m ${rem}s`;
}

export function formatExpiryClock(seconds: number): string {
  const hrs = Math.floor(seconds / 3600);
  const mins = Math.floor((seconds % 3600) / 60);
  const secs = seconds % 60;
  return [hrs, mins, secs].map((v) => String(v).padStart(2, "0")).join(":");
}

function formatTargetWallClock(secondsFromNow: number, nowMs: number, tz: string): string {
  const target = new Date(nowMs + secondsFromNow * 1000);
  try {
    return target.toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
      timeZone: tz && tz !== "LOCAL" ? tz : undefined,
    });
  } catch {
    return target.toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
    });
  }
}

function formatClockHms(ms: number, tz: string): string {
  const target = new Date(ms);
  try {
    return target.toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
      timeZone: tz && tz !== "LOCAL" ? tz : undefined,
    });
  } catch {
    return target.toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
      hour12: false,
    });
  }
}

function computeClockWindowAndExpiry(syncNowMs: number): {
  window: "WINDOW_A" | "WINDOW_B";
  expiryMs: number;
} {
  const sec = Math.floor(syncNowMs / 1000) % 60;
  const minuteStartMs = Math.floor(syncNowMs / 60000) * 60000;
  if (sec < 30) {
    return { window: "WINDOW_A", expiryMs: minuteStartMs + 60000 };
  }
  return { window: "WINDOW_B", expiryMs: minuteStartMs + 120000 };
}

export function ExpirySelector({
  supportedOptions,
  value,
  disabled = false,
  onChange,
}: ExpirySelectorProps) {
  const prefersReducedMotion = useReducedMotion();
  const [gridOpen, setGridOpen] = useState(false);
  const mode = useTerminalStore((s) => s.expiryMode);
  const setMode = useTerminalStore((s) => s.setExpiryMode);
  const [nowMs, setNowMs] = useState(() => Date.now());
  const [serverOffsetMs, setServerOffsetMs] = useState(0);
  const displayTimezone = useTerminalStore(
    (s) => s.chartPreferences.displayTimezone
  );

  useEffect(() => {
    if (mode !== "clock") return;
    let active = true;
    const syncClock = () => {
      tradeService
        .getTradingClock()
        .then((res) => {
          if (!active) return;
          const srvMs = Date.parse(res.server_time);
          if (Number.isFinite(srvMs)) {
            setServerOffsetMs(srvMs - Date.now());
          }
        })
        .catch(() => {});
    };
    syncClock();
    const tickId = window.setInterval(() => setNowMs(Date.now()), 1000);
    const syncId = window.setInterval(syncClock, 30000);
    return () => {
      active = false;
      window.clearInterval(tickId);
      window.clearInterval(syncId);
    };
  }, [mode]);

  const syncNowMs = nowMs + serverOffsetMs;
  const clockInfo = computeClockWindowAndExpiry(syncNowMs);

  const configured = Array.from(
    new Set(supportedOptions.length > 0 ? supportedOptions : [60, 120, 300])
  ).sort((a, b) => a - b);

  const allDisplayOptions = Array.from(
    new Set([...STANDARD_EXPIRIES, ...configured])
  ).sort((a, b) => a - b);

  const stepExpiry = (delta: 1 | -1) => {
    const idx = configured.indexOf(value);
    if (idx === -1) {
      onChange(configured[0] ?? 60);
      return;
    }
    const nextIdx = Math.max(0, Math.min(configured.length - 1, idx + delta));
    onChange(configured[nextIdx]);
  };

  return (
    <div className="relative pt-1">
      <div
        className={`relative rounded-lg border px-2.5 pb-2 pt-3 transition-colors duration-200 ${
          disabled
            ? "border-[#222228] bg-[#0B0B0D] opacity-70"
            : mode === "clock"
            ? "border-[#C9A24B]/45 bg-[#0E0E10] shadow-[0_0_16px_rgba(201,162,75,0.12)]"
            : "border-[#2A2A31] bg-[#0E0E10]"
        }`}
      >
        <span className="absolute -top-2 left-2.5 bg-[#101010] px-1 text-[10px] font-medium text-[#9A978F]">
          Time
        </span>
        <span className="absolute -top-2 right-2.5 bg-[#101010] px-1 text-[9px] font-semibold uppercase tracking-wider text-[#C9A24B]">
          {mode === "clock" ? "CLOCK" : "DURATION"}
        </span>

        <div className="flex items-center justify-between gap-2">
          <button
            type="button"
            disabled={disabled || mode === "clock" || configured.indexOf(value) <= 0}
            onClick={() => stepExpiry(-1)}
            aria-label="Decrease expiry"
            className="flex h-6 w-6 items-center justify-center rounded-full bg-[#222228] text-zinc-300 transition hover:bg-[#2E2E36] hover:text-white disabled:opacity-40"
          >
            <Minus className="h-3 w-3" />
          </button>

          <button
            type="button"
            disabled={disabled || mode === "clock"}
            onClick={() => setGridOpen((v) => !v)}
            title={mode === "clock" ? "Fixed 1m clock expiry" : "Select expiry time"}
            className="font-mono text-sm font-semibold tabular-nums text-white transition-colors hover:text-[#E3C77E] disabled:opacity-90"
          >
            {mode === "clock" ? (
              <motion.span
                key={clockInfo.expiryMs}
                initial={prefersReducedMotion ? false : { opacity: 0.65, y: -2 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.22 }}
                className="inline-block text-[#F5D68B]"
              >
                {formatClockHms(clockInfo.expiryMs, displayTimezone)}
              </motion.span>
            ) : (
              formatExpiryClock(value)
            )}
          </button>

          <button
            type="button"
            disabled={
              disabled || mode === "clock" || configured.indexOf(value) >= configured.length - 1
            }
            onClick={() => stepExpiry(1)}
            aria-label="Increase expiry"
            className="flex h-6 w-6 items-center justify-center rounded-full bg-[#222228] text-zinc-300 transition hover:bg-[#2E2E36] hover:text-white disabled:opacity-40"
          >
            <Plus className="h-3 w-3" />
          </button>
        </div>

        {/* Hidden accessible select preserved for keyboard/screen-reader & test compatibility */}
        <select
          aria-label="Trade expiry selector"
          value={String(value)}
          disabled={disabled}
          onChange={(e) => onChange(Number(e.target.value))}
          className="sr-only"
        >
          {allDisplayOptions.map((sec) => {
            const allowed = configured.includes(sec);
            return (
              <option key={sec} value={String(sec)} disabled={!allowed}>
                {formatExpiryLabel(sec)}
              </option>
            );
          })}
        </select>
      </div>

      <div className="mt-0.5 flex items-center justify-between gap-1 px-0.5">
        {mode === "clock" ? (
          <span
            aria-label="Synchronized clock window"
            className="inline-flex items-center gap-1 font-mono text-[9px] text-zinc-400"
          >
            <span className="tabular-nums">{formatClockHms(syncNowMs, displayTimezone)}</span>
            <span>·</span>
            <AnimatePresence mode="wait" initial={false}>
              <motion.span
                key={clockInfo.window}
                initial={prefersReducedMotion ? false : { opacity: 0, y: 2 }}
                animate={{ opacity: 1, y: 0 }}
                exit={prefersReducedMotion ? undefined : { opacity: 0, y: -2 }}
                transition={{ duration: 0.18 }}
                className={`rounded px-1 py-0.5 font-semibold ${
                  disabled
                    ? "bg-zinc-800/70 text-zinc-500"
                    : "bg-[#C9A24B]/15 text-[#E3C77E]"
                }`}
              >
                {clockInfo.window === "WINDOW_A" ? "Win A (00-29s)" : "Win B (30-59s)"}
              </motion.span>
            </AnimatePresence>
          </span>
        ) : (
          <span className="text-[9px] text-zinc-500">Manual duration</span>
        )}
        <button
          type="button"
          disabled={disabled}
          onClick={() => {
            const next = mode === "duration" ? "clock" : "duration";
            setMode(next);
            if (next === "clock" && configured.includes(60) && value !== 60) {
              onChange(60);
            }
            setGridOpen(false);
            setNowMs(Date.now());
          }}
          className="text-[10px] font-bold uppercase tracking-wider text-sky-400 hover:text-sky-300 disabled:opacity-50"
        >
          SWITCH TIME
        </button>
      </div>

      <AnimatePresence>
        {gridOpen && (
          <motion.div
            initial={prefersReducedMotion ? false : { opacity: 0, y: -4, scale: 0.98 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={prefersReducedMotion ? undefined : { opacity: 0, y: -4, scale: 0.98 }}
            transition={{ duration: 0.16, ease: "easeOut" }}
            className="absolute left-0 right-0 top-full z-30 mt-1 rounded-xl border border-[#C9A24B]/30 bg-[#17171B] p-2 shadow-2xl"
          >
            <div className="grid grid-cols-3 gap-1.5">
              {allDisplayOptions.slice(0, 9).map((sec) => {
                const allowed = configured.includes(sec);
                const selected = value === sec;
                return (
                  <button
                    key={sec}
                    type="button"
                    disabled={disabled || !allowed}
                    onClick={() => {
                      onChange(sec);
                      setGridOpen(false);
                    }}
                    aria-pressed={selected}
                    className={`rounded-md border py-1.5 font-mono text-[11px] font-medium transition-colors ${
                      selected
                        ? "border-[#C9A24B] bg-[#C9A24B]/20 text-[#E3C77E]"
                        : allowed
                        ? "border-[#2A2A31] bg-[#222228] text-zinc-200 hover:border-zinc-500 hover:text-white"
                        : "cursor-not-allowed border-[#1F1F24] bg-[#111114] text-zinc-600 line-through"
                    }`}
                  >
                    {mode === "clock"
                      ? formatTargetWallClock(sec, nowMs, displayTimezone)
                      : formatExpiryLabel(sec)}
                  </button>
                );
              })}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
