import { useEffect, useRef, useState } from "react";
import type { MarketType } from "../../../types/market";
import { useAuthStore } from "../../../stores/useAuthStore";
import type { MarketConnectionStatus } from "../types/terminal";

function buildMarketDataWsUrl(token: string | null): string {
  const configuredWs = import.meta.env.VITE_WS_BASE_URL;
  const qs = token ? `?token=${encodeURIComponent(token)}` : "";
  if (configuredWs) {
    return `${configuredWs.replace(/\/$/, "")}/ws/v1/market-data${qs}`;
  }
  const protocol =
    typeof window !== "undefined" && window.location.protocol === "https:"
      ? "wss:"
      : "ws:";
  const host =
    typeof window !== "undefined" && window.location.host
      ? window.location.host
      : "localhost:5173";
  return `${protocol}//${host}/ws/v1/market-data${qs}`;
}

export interface LiveQuoteMessage {
  event?: "quote_update";
  type?: "quote";
  asset_id: number;
  symbol?: string;
  market_type: MarketType;
  price: string;
  bid?: string | null;
  ask?: string | null;
  timestamp: string;
  provider?: string;
  status?: string;
  is_stale?: boolean;
}

export interface LiveCandleMessage {
  event: "candle_update";
  asset_id: number;
  market_type: MarketType;
  timeframe: string;
  timestamp: string;
  open: string;
  high: string;
  low: string;
  close: string;
  provider?: string;
}

export interface LiveStatusMessage {
  event: "status";
  asset_id: number;
  market_type: MarketType;
  status: string;
  message?: string | null;
  last_update_at?: string | null;
}

interface UseMarketWebSocketOptions {
  onQuote?: (quote: LiveQuoteMessage) => void;
  onCandle?: (candle: LiveCandleMessage) => void;
  onStatus?: (status: LiveStatusMessage) => void;
}

export function useMarketWebSocket(
  assetId: number | null,
  marketType: MarketType | undefined = "LIVE",
  timeframe: string = "1m",
  options: UseMarketWebSocketOptions = {}
) {
  const accessToken = useAuthStore((s) => s.accessToken);
  const [wsConnected, setWsConnected] = useState(false);
  const [wsState, setWsState] = useState<MarketConnectionStatus>("disconnected");
  const handlersRef = useRef(options);
  handlersRef.current = options;

  useEffect(() => {
    if (!assetId) {
      setWsConnected(false);
      setWsState("disconnected");
      return;
    }

    let cancelled = false;
    let ws: WebSocket | null = null;
    let pingTimer: number | null = null;
    let staleTimer: number | null = null;
    let reconnectTimer: number | null = null;
    let attempt = 0;
    const maxReconnectAttempts = 5;

    const resetStaleWatchdog = () => {
      if (staleTimer) window.clearTimeout(staleTimer);
      staleTimer = window.setTimeout(() => {
        if (!cancelled) {
          setWsState((prev) => (prev === "connected" ? "stale" : prev));
        }
      }, 45000);
    };

    const connect = () => {
      if (cancelled) return;
      setWsState("connecting");
      try {
        ws = new WebSocket(buildMarketDataWsUrl(accessToken));
      } catch {
        setWsConnected(false);
        setWsState("disconnected");
        return;
      }

      ws.onopen = () => {
        if (cancelled || !ws) return;
        attempt = 0;
        setWsConnected(true);
        ws.send(
          JSON.stringify({
            action: "subscribe",
            asset_id: assetId,
            market_type: marketType,
            timeframe,
          })
        );
        pingTimer = window.setInterval(() => {
          if (ws?.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ action: "ping" }));
          }
        }, 25000);
      };

      ws.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data);
          if (payload?.event === "quote_update" || payload?.type === "quote") {
            const q = payload as LiveQuoteMessage;
            if (q.asset_id === assetId && q.market_type === marketType) {
              setWsState(q.is_stale ? "stale" : "connected");
              resetStaleWatchdog();
              handlersRef.current.onQuote?.(q);
            }
          } else if (payload?.event === "candle_update") {
            const c = payload as LiveCandleMessage;
            if (
              c.asset_id === assetId &&
              c.market_type === marketType &&
              c.timeframe === timeframe
            ) {
              setWsState("connected");
              resetStaleWatchdog();
              handlersRef.current.onCandle?.(c);
            }
          } else if (payload?.event === "status") {
            const st = payload as LiveStatusMessage;
            if (st.asset_id === assetId && st.market_type === marketType) {
              const normalized = st.status?.toUpperCase();
              if (normalized === "CONNECTED") setWsState("connected");
              else if (normalized === "STALE") setWsState("stale");
              else if (normalized === "DELAYED") setWsState("delayed");
              else if (normalized === "DISCONNECTED") setWsState("disconnected");
              else setWsState("unavailable");
              handlersRef.current.onStatus?.(st);
            }
          }
        } catch {
          // Ignore malformed frames
        }
      };

      ws.onclose = () => {
        setWsConnected(false);
        if (pingTimer) window.clearInterval(pingTimer);
        if (staleTimer) window.clearTimeout(staleTimer);
        if (!cancelled && attempt < maxReconnectAttempts) {
          setWsState("connecting");
          const delay = Math.min(15000, 1000 * Math.pow(2, attempt));
          attempt += 1;
          reconnectTimer = window.setTimeout(connect, delay);
        } else if (!cancelled) {
          setWsState("disconnected");
        }
      };

      ws.onerror = () => {
        setWsConnected(false);
      };
    };

    connect();

    return () => {
      cancelled = true;
      setWsConnected(false);
      if (pingTimer) window.clearInterval(pingTimer);
      if (staleTimer) window.clearTimeout(staleTimer);
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      if (ws && ws.readyState <= WebSocket.OPEN) {
        try {
          ws.send(
            JSON.stringify({
              action: "unsubscribe",
              asset_id: assetId,
              market_type: marketType,
              timeframe,
            })
          );
        } catch {
          // Ignore close transition errors
        }
        ws.close();
      }
    };
  }, [assetId, marketType, timeframe, accessToken]);

  return { wsConnected, wsState };
}
