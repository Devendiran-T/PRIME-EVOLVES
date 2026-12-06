import { useQueryClient } from "@tanstack/react-query";
import { motion, useReducedMotion } from "framer-motion";
import { useEffect, useState } from "react";
import { accountService } from "../../../services/accountService";
import { useAuthStore } from "../../../stores/useAuthStore";
import type { Asset } from "../../../types/market";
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
    setSelectedAssetId,
    setTimeframe,
    setExpirySeconds,
    setTradeInteraction,
    addNotification,
  } = useTerminalStore();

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
    queryClient.invalidateQueries({ queryKey: ["trade-history"] });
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
        initialAssetsQuery.data.items.find((a) => a.is_tradable) ??
        initialAssetsQuery.data.items[0];
      setSelectedAssetId(firstTradable.id);
    }
  }, [selectedAssetId, initialAssetsQuery.data, setSelectedAssetId]);

  const selectedAsset: Asset | null =
    assetDetailQuery.data ??
    initialAssetsQuery.data?.items.find((a) => a.id === selectedAssetId) ??
    null;

  const handleAssetSelect = (asset: Asset) => {
    setSelectedAssetId(asset.id);
    setTradeInteraction("idle", null, null);
    if (asset.supported_timeframes.length > 0) {
      setTimeframe(asset.supported_timeframes[0]);
    }
    if (asset.supported_expiry_options.length > 0) {
      setExpirySeconds(asset.supported_expiry_options[0]);
    }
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
              />
            </motion.div>

            <motion.div
              initial={prefersReducedMotion ? false : { opacity: 0, x: 12 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.35, delay: 0.14 }}
              className="hidden lg:flex"
            >
              <TradingPanel asset={selectedAsset} />
            </motion.div>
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

      <MobileTerminalLayout selectedAsset={selectedAsset} />

      <AssetPairPopover
        open={pairPopoverOpen}
        onClose={() => setPairPopoverOpen(false)}
        onAssetSelect={handleAssetSelect}
      />
    </div>
  );
}
