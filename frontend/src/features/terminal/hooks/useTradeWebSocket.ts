import { useEffect, useRef } from "react";
import { useAuthStore } from "../../../stores/useAuthStore";

const WS_BASE_URL =
  import.meta.env.VITE_WS_BASE_URL ||
  `${window.location.protocol === "https:" ? "wss:" : "ws:"}//${window.location.host}`;

export interface TradeWebSocketPayload {
  type: string;
  trade_id?: string;
  symbol?: string;
  direction?: string;
  result?: string;
  profit_loss?: string | null;
  amount?: string;
}

export function useTradeWebSocket(
  accountId: number | null,
  onTradeEvent: (payload?: TradeWebSocketPayload) => void
) {
  const accessToken = useAuthStore((s) => s.accessToken);
  const handlerRef = useRef(onTradeEvent);
  handlerRef.current = onTradeEvent;

  useEffect(() => {
    if (!accountId || !accessToken) return;

    let cancelled = false;
    let ws: WebSocket | null = null;
    let pingTimer: number | null = null;

    try {
      ws = new WebSocket(
        `${WS_BASE_URL}/ws/trades/${accountId}?token=${encodeURIComponent(accessToken)}`
      );
    } catch {
      return;
    }

    ws.onopen = () => {
      if (cancelled) return;
      pingTimer = window.setInterval(() => {
        if (ws?.readyState === WebSocket.OPEN) {
          ws.send(JSON.stringify({ type: "ping" }));
        }
      }, 25000);
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data) as TradeWebSocketPayload;
        if (msg?.type && msg.type !== "pong" && msg.type !== "connected") {
          handlerRef.current(msg);
        }
      } catch {
        // Ignore malformed frames
      }
    };

    return () => {
      cancelled = true;
      if (pingTimer) window.clearInterval(pingTimer);
      if (ws && ws.readyState <= WebSocket.OPEN) {
        ws.close();
      }
    };
  }, [accountId, accessToken]);
}
