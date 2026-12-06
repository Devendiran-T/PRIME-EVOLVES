import { ListFilter, Sliders, X } from "lucide-react";
import type { Asset } from "../../../types/market";
import { useTerminalStore } from "../stores/useTerminalStore";
import { TradingPanel } from "./TradingPanel";

interface MobileTerminalLayoutProps {
  selectedAsset: Asset | null;
}

export function MobileTerminalLayout({
  selectedAsset,
}: MobileTerminalLayoutProps) {
  const {
    mobileTradeSheetOpen,
    setMobileTradeSheetOpen,
    setMobileAssetDrawerOpen,
  } = useTerminalStore();

  return (
    <>
      {/* Sticky mobile quick-action bar */}
      <div className="fixed inset-x-0 bottom-0 z-30 flex items-center gap-2 border-t border-borderSubtle bg-surface px-3 py-2.5 lg:hidden">
        <button
          type="button"
          onClick={() => setMobileAssetDrawerOpen(true)}
          className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-md border border-borderSubtle bg-canvas py-2 text-xs font-semibold text-slate-200"
        >
          <ListFilter className="h-3.5 w-3.5" />
          <span>{selectedAsset ? selectedAsset.symbol : "Assets"}</span>
        </button>

        <button
          type="button"
          onClick={() => setMobileTradeSheetOpen(true)}
          className="inline-flex flex-1 items-center justify-center gap-1.5 rounded-md bg-accent py-2 text-xs font-bold uppercase tracking-wider text-slate-950"
        >
          <Sliders className="h-3.5 w-3.5" />
          <span>Trade Ticket</span>
        </button>
      </div>

      {/* Mobile Trade Control Bottom Sheet */}
      {mobileTradeSheetOpen && (
        <div className="fixed inset-0 z-50 flex flex-col justify-end lg:hidden">
          <div
            className="fixed inset-0 bg-black/70"
            onClick={() => setMobileTradeSheetOpen(false)}
          />
          <div className="relative z-10 max-h-[85vh] overflow-y-auto rounded-t-2xl border-t border-borderSubtle bg-surface">
            <div className="flex items-center justify-between border-b border-borderSubtle px-4 py-3">
              <span className="text-xs font-semibold uppercase tracking-wider text-white">
                Order Controls
              </span>
              <button
                type="button"
                onClick={() => setMobileTradeSheetOpen(false)}
                aria-label="Close mobile trade sheet"
                className="rounded p-1 text-slate-400 hover:bg-elevated hover:text-white"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <TradingPanel asset={selectedAsset} />
          </div>
        </div>
      )}
    </>
  );
}
