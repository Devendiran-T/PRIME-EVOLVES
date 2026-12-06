import { Search, X } from "lucide-react";

interface AssetSearchProps {
  value: string;
  onChange: (value: string) => void;
}

export function AssetSearch({ value, onChange }: AssetSearchProps) {
  return (
    <div className="relative">
      <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
      <input
        type="text"
        value={value}
        onChange={(e) => onChange(e.target.value)}
        placeholder="Search symbol or asset..."
        aria-label="Search assets"
        className="w-full rounded-md border border-borderSubtle bg-canvas py-1.5 pl-8 pr-7 text-xs text-slate-100 placeholder:text-slate-500 focus:border-accent focus:outline-none"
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
  );
}
