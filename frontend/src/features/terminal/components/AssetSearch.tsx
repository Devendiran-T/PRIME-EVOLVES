import { Search, X } from "lucide-react";
import { useEffect, useState } from "react";

interface AssetSearchProps {
  value: string;
  onChange: (value: string) => void;
}

const HISTORY_KEY = "pe_asset_search_history";

export function AssetSearch({ value, onChange }: AssetSearchProps) {
  const [history, setHistory] = useState<string[]>(() => {
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      const parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed.slice(0, 4) : [];
    } catch {
      return [];
    }
  });

  useEffect(() => {
    const trimmed = value.trim();
    if (trimmed.length < 2) return;
    const timer = window.setTimeout(() => {
      setHistory((prev) => {
        const next = [trimmed, ...prev.filter((q) => q.toLowerCase() !== trimmed.toLowerCase())].slice(0, 4);
        try {
          localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
        } catch {
          // ignore storage errors
        }
        return next;
      });
    }, 600);
    return () => window.clearTimeout(timer);
  }, [value]);

  return (
    <div className="space-y-1.5">
      <div className="relative">
        <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
        <input
          type="text"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          placeholder="Search symbol or asset..."
          aria-label="Search assets"
          className="w-full rounded-md border border-borderSubtle bg-canvas py-1.5 pl-8 pr-7 text-xs text-slate-100 placeholder:text-slate-500 focus:border-gold/60 focus:outline-none"
        />
        {value && (
          <button
            type="button"
            onClick={() => onChange("")}
            aria-label="Clear asset search"
            className="absolute right-2 top-1/2 -translate-y-1/2 text-slate-500 hover:text-slate-200"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        )}
      </div>

      {!value && history.length > 0 && (
        <div className="flex flex-wrap items-center gap-1">
          {history.map((term) => (
            <button
              key={term}
              type="button"
              onClick={() => onChange(term)}
              className="rounded border border-[#292929] bg-[#121212] px-1.5 py-0.5 text-[10px] text-zinc-400 transition hover:border-gold/40 hover:text-champagne"
            >
              {term}
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
