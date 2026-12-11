import { useQueryClient } from "@tanstack/react-query";
import { ChevronLeft, ChevronRight } from "lucide-react";
import { motion, useReducedMotion } from "framer-motion";
import { useEffect, useState } from "react";
import { accountService } from "../../../services/accountService";
import { marketService } from "../../../services/marketService";
import { useAuthStore } from "../../../stores/useAuthStore";
import type { Asset } from "../../../types/market";
import type { ChartType } from "../types/terminal";
import {
  deriveConnectionStatus,
  useActiveAccountQuery,
  useProviderStatuses,
  useTerminalAssetDetail,
  useTerminalAssets,
} from "../hooks/useTerminalData";
import { useTradeWebSocket } from "../hooks/useTradeWebSocket";
import { useTerminalStore } from "../stores/useTerminalStore";
import { AssetPairPopover } from "./AssetPairPopover";
import { AssetSidebar } from "./AssetSidebar";
import { BottomTradePanel } from "./BottomTradePanel";
import { ChartContainer } from "./ChartContainer";
import { MobileTerminalLayout } from "./MobileTerminalLayout";
import { TerminalHeader } from "./TerminalHeader";
import { TerminalIconRail } from "./TerminalIconRail";
import { TradingPanel } from "./TradingPanel";

export function TerminalLayout() {
  const prefersReducedMotion = useReducedMotion();
  const [pairPopoverOpen, setPairPopoverOpen] = useState(false);
  const queryClient = useQueryClient();
  const { activeAccount, setActiveAccount } = useAuthStore();
  const {
    selectedAssetId,
    openAssetTabs,
    openAssetTab,
    hydrateChartPreferences,
    addNotification,
    tabletTradePanelCollapsed,
    setTabletTradePanelCollapsed,
  } = useTerminalStore();

  useEffect(() => {
    let active = true;
    marketService
      .getChartPreferences()
      .then((prefs) => {
        if (!active || !prefs) return;
        hydrateChartPreferences({
          chartType: prefs.chart_type as ChartType,
          displayTimezone: prefs.display_timezone,
          showGrid: prefs.show_grid,
          crosshairEnabled: prefs.show_crosshair,
          showPriceScale: prefs.show_price_scale,
          showTimeScale: prefs.show_time_scale,
          showLastPriceLine: prefs.show_last_price_line,
          upColor: prefs.up_color,
          downColor: prefs.down_color,
          backgroundColor: prefs.background_color,
        });
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [hydrateChartPreferences]);

  const initialAssetsQuery = useTerminalAssets({});
  const assetDetailQuery = useTerminalAssetDetail(selectedAssetId);
  const providersQuery = useProviderStatuses();
  const activeAccountQuery = useActiveAccountQuery();

  useEffect(() => {
    if (activeAccountQuery.data) {
      setActiveAccount(activeAccountQuery.data);
    }
  }, [activeAccountQuery.data, setActiveAccount]);

  useTradeWebSocket(activeAccount?.id ?? null, (eventPayload) => {
    queryClient.invalidateQueries({ queryKey: ["open-trades"] });
    if (
      eventPayload?.type &&
      ["trade_won", "trade_lost", "trade_draw", "trade_cancelled", "trade_rejected"].includes(
        eventPayload.type
      )
    ) {
      queryClient.invalidateQueries({ queryKey: ["trade-history"] });
    }
    accountService
      .getActiveAccount()
      .then(setActiveAccount)
      .catch(() => {});
    if (eventPayload?.type) {
      const symbol = eventPayload.symbol ?? "Instrument";
      const typeLabel = eventPayload.type.replace(/_/g, " ").toUpperCase();
      const pnlText =
        eventPayload.profit_loss !== null && eventPayload.profit_loss !== undefined
          ? ` (P&L: ${Number(eventPayload.profit_loss) >= 0 ? "+" : ""}${Number(eventPayload.profit_loss).toFixed(2)})`
          : "";
      addNotification({
        title: typeLabel,
        message: `${symbol} ${eventPayload.direction ?? ""} ${eventPayload.trade_id ?? ""}${pnlText}`.trim(),
        tone:
          eventPayload.type === "trade_won"
            ? "success"
            : eventPayload.type === "trade_lost"
            ? "danger"
            : "gold",
      });
    }
  });

  useEffect(() => {
    if (selectedAssetId === null && initialAssetsQuery.data?.items.length) {
      const firstTradable =
        initialAssetsQuery.data.items.find(
          (a) => a.is_tradable && a.primary_provider_code === "coinbase_public"
        ) ??
        initialAssetsQuery.data.items.find(
          (a) => a.is_tradable && a.category_code === "CRYPTO"
        ) ??
        initialAssetsQuery.data.items.find((a) => a.is_tradable) ??
        initialAssetsQuery.data.items[0];
      openAssetTab(firstTradable);
    }
  }, [selectedAssetId, initialAssetsQuery.data, openAssetTab]);

  const selectedAsset: Asset | null =
    assetDetailQuery.data ??
    initialAssetsQuery.data?.items.find((a) => a.id === selectedAssetId) ??
    null;

  useEffect(() => {
    if (
      selectedAsset &&
      !openAssetTabs.some(
        (t) =>
          t.assetId === selectedAsset.id &&
          t.marketType === selectedAsset.market_type
      )
    ) {
      openAssetTab(selectedAsset);
    }
  }, [selectedAsset, openAssetTabs, openAssetTab]);

  const handleAssetSelect = (asset: Asset) => {
    openAssetTab(asset);
  };

  const connectionStatus = deriveConnectionStatus(
    selectedAsset?.primary_provider_code,
    providersQuery.data,
    assetDetailQuery.isFetching || providersQuery.isFetching
  );

  const handleRefresh = () => {
    initialAssetsQuery.refetch();
    providersQuery.refetch();
    if (selectedAssetId) {
      assetDetailQuery.refetch();
    }
  };

  return (
    <div className="flex min-h-screen flex-col bg-[#050505] pb-14 text-white lg:h-screen lg:overflow-hidden lg:pb-0">
      <motion.div
        initial={prefersReducedMotion ? false : { opacity: 0, y: -8 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.3 }}
      >
        <TerminalHeader
          selectedAsset={selectedAsset}
          connectionStatus={connectionStatus}
          onOpenPairSelector={() => setPairPopoverOpen(true)}
        />
      </motion.div>

      <div className="flex min-h-0 flex-1 overflow-hidden">
        <TerminalIconRail />

        <motion.div
          initial={prefersReducedMotion ? false : { opacity: 0, x: -12 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.35, delay: 0.06 }}
          className="flex min-h-0"
        >
          <AssetSidebar onAssetSelect={handleAssetSelect} />
        </motion.div>

        <div className="flex min-w-0 flex-1 flex-col overflow-hidden">
          <div className="flex min-h-0 flex-1 overflow-hidden">
            <motion.div
              initial={prefersReducedMotion ? false : { opacity: 0 }}
              animate={{ opacity: 1 }}
              transition={{ duration: 0.35, delay: 0.1 }}
              className="flex min-w-0 flex-1"
            >
              <ChartContainer
                asset={selectedAsset}
                isLoading={assetDetailQuery.isLoading && !selectedAsset}
                connectionStatus={connectionStatus}
                onOpenPairSelector={() => setPairPopoverOpen(true)}
                hideTopBars
              />
            </motion.div>

            {/* Desktop docked / Tablet collapsible trading panel */}
            <div className="hidden md:flex">
              {tabletTradePanelCollapsed && (
                <button
                  type="button"
                  onClick={() => setTabletTradePanelCollapsed(false)}
                  aria-label="Expand trading panel"
                  className="flex items-center border-l border-[#292929] bg-[#101010] px-1.5 text-zinc-400 hover:bg-[#191919] hover:text-champagne lg:hidden"
                >
                  <ChevronLeft className="h-4 w-4" />
                </button>
              )}
              <motion.div
                initial={prefersReducedMotion ? false : { opacity: 0, x: 12 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ duration: 0.35, delay: 0.14 }}
                className={`relative ${tabletTradePanelCollapsed ? "hidden lg:flex" : "flex"}`}
              >
                <button
                  type="button"
                  onClick={() => setTabletTradePanelCollapsed(true)}
                  aria-label="Collapse trading panel"
                  className="absolute left-1 top-3 z-10 rounded border border-[#292929] bg-[#151515] p-1 text-zinc-400 hover:text-white md:block lg:hidden"
                >
                  <ChevronRight className="h-3.5 w-3.5" />
                </button>
                <TradingPanel
                  asset={selectedAsset}
                  connectionStatus={connectionStatus}
                  hideAccountBox
                />
              </motion.div>
            </div>
          </div>

          <motion.div
            initial={prefersReducedMotion ? false : { opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.35, delay: 0.18 }}
          >
            <BottomTradePanel
              selectedAsset={selectedAsset}
              onRefresh={handleRefresh}
            />
          </motion.div>
        </div>
      </div>

      <MobileTerminalLayout
        selectedAsset={selectedAsset}
        connectionStatus={connectionStatus}
      />

      <AssetPairPopover
        open={pairPopoverOpen}
        onClose={() => setPairPopoverOpen(false)}
        onAssetSelect={handleAssetSelect}
      />
    </div>
  );
}
