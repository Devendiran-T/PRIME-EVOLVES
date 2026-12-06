import { create } from "zustand";
import type { ChartDrawingData } from "../services/chartAnalysisService";
import type { IndicatorSettings } from "../utils/indicatorEngine";

export interface ActiveIndicatorInstance {
  id: string; // indicatorId e.g. "sma", "rsi"
  backendId?: number;
  settings: IndicatorSettings;
  visibility: boolean;
}

export interface ChartDrawingItem {
  localId: string;
  backendId?: number;
  drawingType: string;
  data: ChartDrawingData;
}

interface ChartAnalysisState {
  activeIndicators: ActiveIndicatorInstance[];
  favoriteIndicators: string[];
  recentIndicators: string[];
  editingIndicatorId: string | null;
  templatesModalOpen: boolean;

  drawings: ChartDrawingItem[];
  selectedDrawingId: string | null;
  undoStack: ChartDrawingItem[][];
  redoStack: ChartDrawingItem[][];

  setActiveIndicators: (items: ActiveIndicatorInstance[]) => void;
  addOrEnableIndicator: (
    id: string,
    defaultSettings: IndicatorSettings,
    backendId?: number
  ) => void;
  updateIndicatorSettings: (
    id: string,
    settings: IndicatorSettings,
    visibility?: boolean
  ) => void;
  removeActiveIndicator: (id: string) => void;
  resetIndicators: () => void;
  toggleFavoriteIndicator: (id: string) => void;
  setEditingIndicatorId: (id: string | null) => void;
  setTemplatesModalOpen: (open: boolean) => void;

  setDrawings: (items: ChartDrawingItem[], pushHistory?: boolean) => void;
  addDrawing: (item: ChartDrawingItem) => void;
  updateDrawingLocal: (localId: string, data: ChartDrawingData) => void;
  deleteDrawingLocal: (localId: string) => void;
  clearDrawingsLocal: () => void;
  setSelectedDrawingId: (localId: string | null) => void;
  undoDrawing: () => void;
  redoDrawing: () => void;
}

export const useChartAnalysisStore = create<ChartAnalysisState>((set) => ({
  activeIndicators: [],
  favoriteIndicators: ["sma", "ema", "rsi", "macd", "bollinger"],
  recentIndicators: [],
  editingIndicatorId: null,
  templatesModalOpen: false,

  drawings: [],
  selectedDrawingId: null,
  undoStack: [],
  redoStack: [],

  setActiveIndicators: (activeIndicators) => set({ activeIndicators }),

  addOrEnableIndicator: (id, defaultSettings, backendId) =>
    set((s) => {
      const exists = s.activeIndicators.some((i) => i.id === id);
      const recent = [id, ...s.recentIndicators.filter((r) => r !== id)].slice(0, 6);
      if (exists) {
        return { recentIndicators: recent };
      }
      return {
        activeIndicators: [
          ...s.activeIndicators,
          { id, backendId, settings: { ...defaultSettings }, visibility: true },
        ],
        recentIndicators: recent,
      };
    }),

  updateIndicatorSettings: (id, settings, visibility) =>
    set((s) => ({
      activeIndicators: s.activeIndicators.map((item) =>
        item.id === id
          ? {
              ...item,
              settings: { ...item.settings, ...settings },
              visibility: visibility !== undefined ? visibility : item.visibility,
            }
          : item
      ),
    })),

  removeActiveIndicator: (id) =>
    set((s) => ({
      activeIndicators: s.activeIndicators.filter((item) => item.id !== id),
      editingIndicatorId: s.editingIndicatorId === id ? null : s.editingIndicatorId,
    })),

  resetIndicators: () => set({ activeIndicators: [], editingIndicatorId: null }),

  toggleFavoriteIndicator: (id) =>
    set((s) => ({
      favoriteIndicators: s.favoriteIndicators.includes(id)
        ? s.favoriteIndicators.filter((f) => f !== id)
        : [...s.favoriteIndicators, id],
    })),

  setEditingIndicatorId: (editingIndicatorId) => set({ editingIndicatorId }),
  setTemplatesModalOpen: (templatesModalOpen) => set({ templatesModalOpen }),

  setDrawings: (drawings, pushHistory = false) =>
    set((s) => ({
      drawings,
      undoStack: pushHistory ? [...s.undoStack.slice(-29), s.drawings] : s.undoStack,
      redoStack: pushHistory ? [] : s.redoStack,
    })),

  addDrawing: (item) =>
    set((s) => ({
      undoStack: [...s.undoStack.slice(-29), s.drawings],
      redoStack: [],
      drawings: [...s.drawings, item],
      selectedDrawingId: item.localId,
    })),

  updateDrawingLocal: (localId, data) =>
    set((s) => ({
      undoStack: [...s.undoStack.slice(-29), s.drawings],
      redoStack: [],
      drawings: s.drawings.map((d) => (d.localId === localId ? { ...d, data } : d)),
    })),

  deleteDrawingLocal: (localId) =>
    set((s) => ({
      undoStack: [...s.undoStack.slice(-29), s.drawings],
      redoStack: [],
      drawings: s.drawings.filter((d) => d.localId !== localId),
      selectedDrawingId: s.selectedDrawingId === localId ? null : s.selectedDrawingId,
    })),

  clearDrawingsLocal: () =>
    set((s) => ({
      undoStack: [...s.undoStack.slice(-29), s.drawings],
      redoStack: [],
      drawings: [],
      selectedDrawingId: null,
    })),

  setSelectedDrawingId: (selectedDrawingId) => set({ selectedDrawingId }),

  undoDrawing: () =>
    set((s) => {
      if (s.undoStack.length === 0) return s;
      const previous = s.undoStack[s.undoStack.length - 1];
      return {
        drawings: previous,
        undoStack: s.undoStack.slice(0, -1),
        redoStack: [...s.redoStack, s.drawings],
        selectedDrawingId: null,
      };
    }),

  redoDrawing: () =>
    set((s) => {
      if (s.redoStack.length === 0) return s;
      const next = s.redoStack[s.redoStack.length - 1];
      return {
        drawings: next,
        redoStack: s.redoStack.slice(0, -1),
        undoStack: [...s.undoStack, s.drawings],
        selectedDrawingId: null,
      };
    }),
}));
