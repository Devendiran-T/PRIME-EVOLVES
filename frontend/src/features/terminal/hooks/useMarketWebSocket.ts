import { useEffect, useRef, useState } from "react";

const WS_BASE_URL =
  import.meta.env.VITE_WS_BASE_URL || "ws://localhost:8000";

export interface LiveQuoteMessage {
  type: "quote";
  asset_id: number;
  market_type: "LIVE" | "OTC";
  price: string;
  timestamp: string;
  source: string;
}

export function useMarketWebSocket(
  assetId: number | null,
  onQuote?: (quote: LiveQuoteMessage) => void
) {
  const [wsConnected, setWsConnected] = useState(false);
  const handlerRef = useRef(onQuote);
  handlerRef.current = onQuote;

  useEffect(() => {
    if (!assetId) {
      setWsConnected(false);
      return;
    }

    let cancelled = false;
    let ws: WebSocket | null = null;
    let pingTimer: number | null = null;
    let reconnectTimer: number | null = null;
    let attempt = 0;

    const connect = () => {
      if (cancelled) return;
      try {
        ws = new WebSocket(`${WS_BASE_URL}/ws/market/${assetId}`);
      } catch {
        setWsConnected(false);
        return;
      }

      ws.onopen = () => {
        if (cancelled) return;
        attempt = 0;
        setWsConnected(true);
        pingTimer = window.setInterval(() => {
          if (ws?.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: "ping" }));
          }
        }, 25000);
      };

      ws.onmessage = (event) => {
        try {
          const payload = JSON.parse(event.data);
          if (payload?.type === "quote" && handlerRef.current) {
            handlerRef.current(payload as LiveQuoteMessage);
          }
        } catch {
          // Ignore malformed frames
        }
      };

      ws.onclose = () => {
        setWsConnected(false);
        if (pingTimer) window.clearInterval(pingTimer);
        if (!cancelled) {
          const delay = Math.min(15000, 1000 * Math.pow(2, attempt));
          attempt += 1;
          reconnectTimer = window.setTimeout(connect, delay);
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
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      if (ws && ws.readyState <= WebSocket.OPEN) {
        ws.close();
      }
    };
  }, [assetId]);

  return { wsConnected };
}
