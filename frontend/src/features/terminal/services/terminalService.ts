import type { TradeDirection } from "../types/terminal";

export interface TradeOrderPayload {
  assetId: number;
  direction: TradeDirection;
  amount: string;
  expirySeconds: number;
  accountId: number;
}

export const terminalService = {
  /**
   * Safe integration placeholder until the backend trading engine endpoint
   * is implemented. Never fabricates a successful execution response.
   */
  async submitTradePlaceholder(
    payload: TradeOrderPayload
  ): Promise<{ accepted: boolean; message: string }> {
    return {
      accepted: false,
      message: `Order validated (${payload.direction} ${payload.amount} for ${payload.expirySeconds}s), awaiting trading engine integration.`,
    };
  },
};
