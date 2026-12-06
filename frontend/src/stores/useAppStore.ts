import { create } from "zustand";

export type ActiveAccountMode = "DEMO" | "REAL";

interface AppState {
  activeAccountMode: ActiveAccountMode;
  sidebarOpen: boolean;
  selectedCategory: string | null;
  setActiveAccountMode: (mode: ActiveAccountMode) => void;
  setSidebarOpen: (open: boolean) => void;
  setSelectedCategory: (category: string | null) => void;
}

export const useAppStore = create<AppState>((set) => ({
  activeAccountMode: "DEMO",
  sidebarOpen: true,
  selectedCategory: null,
  setActiveAccountMode: (mode) =>
    set({
      // REAL mode stays locked until legal/regulatory activation
      activeAccountMode: mode === "REAL" ? "DEMO" : mode,
    }),
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
  setSelectedCategory: (category) => set({ selectedCategory: category }),
}));
