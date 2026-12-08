import { create } from "zustand";

export type ActiveAccountMode = "DEMO" | "REAL";

interface AppState {
  activeAccountMode: ActiveAccountMode;
  sidebarOpen: boolean;
  sidebarCollapsed: boolean;
  adminSidebarCollapsed: boolean;
  selectedCategory: string | null;
  setActiveAccountMode: (mode: ActiveAccountMode) => void;
  setSidebarOpen: (open: boolean) => void;
  setSidebarCollapsed: (collapsed: boolean) => void;
  setAdminSidebarCollapsed: (collapsed: boolean) => void;
  setSelectedCategory: (category: string | null) => void;
}

export const useAppStore = create<AppState>((set) => ({
  activeAccountMode: "DEMO",
  sidebarOpen: false,
  sidebarCollapsed: false,
  adminSidebarCollapsed: false,
  selectedCategory: null,
  setActiveAccountMode: (mode) =>
    set({
      // REAL mode stays locked until legal/regulatory activation
      activeAccountMode: mode === "REAL" ? "DEMO" : mode,
    }),
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
  setSidebarCollapsed: (collapsed) => set({ sidebarCollapsed: collapsed }),
  setAdminSidebarCollapsed: (collapsed) => set({ adminSidebarCollapsed: collapsed }),
  setSelectedCategory: (category) => set({ selectedCategory: category }),
}));
