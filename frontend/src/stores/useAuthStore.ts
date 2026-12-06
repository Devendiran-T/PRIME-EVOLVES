import { create } from "zustand";
import type { AuthUser, TradingAccount } from "../types/auth";

interface AuthState {
  // Access token is kept strictly in memory (never in localStorage).
  accessToken: string | null;
  user: AuthUser | null;
  activeAccount: TradingAccount | null;
  isInitializing: boolean;
  setAccessToken: (token: string | null) => void;
  setUser: (user: AuthUser | null) => void;
  setActiveAccount: (account: TradingAccount | null) => void;
  setInitializing: (loading: boolean) => void;
  clearAuth: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  accessToken: null,
  user: null,
  activeAccount: null,
  isInitializing: true,
  setAccessToken: (accessToken) => set({ accessToken }),
  setUser: (user) => set({ user }),
  setActiveAccount: (activeAccount) => set({ activeAccount }),
  setInitializing: (isInitializing) => set({ isInitializing }),
  clearAuth: () =>
    set({
      accessToken: null,
      user: null,
      activeAccount: null,
      isInitializing: false,
    }),
}));
