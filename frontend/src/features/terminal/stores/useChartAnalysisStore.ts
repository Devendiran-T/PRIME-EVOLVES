import { create } from "zustand";
import type { ChartDrawingData } from "../services/chartAnalysisService";
import type { IndicatorSettings } from "../utils/indicatorEngine";

export interface ActiveIndicatorInstance {
  instanceId?: string;
  id: string; // indicator type e.g. "sma", "ema", "rsi"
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

const MULTI_INSTANCE_INDICATORS = new Set(["sma", "ema", "wma"]);

function nextInstanceId(indicatorId: string, backendId?: number): string {
  return backendId
    ? `${indicatorId}-srv-${backendId}`
    : `${indicatorId}-${Date.now()}-${Math.random().toString(36).slice(2, 6)}`;
}

function matchesInstance(item: ActiveIndicatorInstance, key: string): boolean {
  return (item.instanceId ?? item.id) === key || item.id === key;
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
  ) => ActiveIndicatorInstance;
  updateIndicatorSettings: (
    targetKey: string,
    settings: IndicatorSettings,
    visibility?: boolean
  ) => void;
  toggleIndicatorVisibility: (targetKey: string) => void;
  removeActiveIndicator: (targetKey: string) => void;
  resetIndicators: () => void;
  toggleFavoriteIndicator: (id: string) => void;
  setEditingIndicatorId: (key: string | null) => void;
  setTemplatesModalOpen: (open: boolean) => void;

  setDrawings: (items: ChartDrawingItem[], pushHistory?: boolean) => void;
  addDrawing: (item: ChartDrawingItem) => void;
  updateDrawingLocal: (localId: string, data: ChartDrawingData) => void;
  duplicateDrawingLocal: (localId: string) => ChartDrawingItem | null;
  deleteDrawingLocal: (localId: string) => void;
  clearDrawingsLocal: () => void;
  setSelectedDrawingId: (localId: string | null) => void;
  undoDrawing: () => void;
  redoDrawing: () => void;
}

export const useChartAnalysisStore = create<ChartAnalysisState>((set, get) => ({
  activeIndicators: [],
  favoriteIndicators: ["sma", "ema", "rsi", "macd", "bollinger"],
  recentIndicators: [],
  editingIndicatorId: null,
  templatesModalOpen: false,

  drawings: [],
  selectedDrawingId: null,
  undoStack: [],
  redoStack: [],

  setActiveIndicators: (items) =>
    set({
      activeIndicators: items.map((item) => ({
        ...item,
        instanceId: item.instanceId ?? nextInstanceId(item.id, item.backendId),
      })),
    }),

  addOrEnableIndicator: (id, defaultSettings, backendId) => {
    const state = get();
    const allowMultiple = MULTI_INSTANCE_INDICATORS.has(id);
    const sameConfig = state.activeIndicators.find(
      (i) =>
        i.id === id &&
        JSON.stringify(i.settings) === JSON.stringify(defaultSettings)
    );
    const existingSingle = !allowMultiple
      ? state.activeIndicators.find((i) => i.id === id)
      : sameConfig;

    const recent = [id, ...state.recentIndicators.filter((r) => r !== id)].slice(0, 6);
    if (existingSingle) {
      set({ recentIndicators: recent });
      return existingSingle;
    }

    const nextItem: ActiveIndicatorInstance = {
      instanceId: nextInstanceId(id, backendId),
      id,
      backendId,
      settings: { ...defaultSettings },
      visibility: true,
    };
    set({
      activeIndicators: [...state.activeIndicators, nextItem],
      recentIndicators: recent,
    });
    return nextItem;
  },

  updateIndicatorSettings: (targetKey, settings, visibility) =>
    set((s) => ({
      activeIndicators: s.activeIndicators.map((item) =>
        matchesInstance(item, targetKey)
          ? {
              ...item,
              settings: { ...item.settings, ...settings },
              visibility: visibility !== undefined ? visibility : item.visibility,
            }
          : item
      ),
    })),

  toggleIndicatorVisibility: (targetKey) =>
    set((s) => ({
      activeIndicators: s.activeIndicators.map((item) =>
        matchesInstance(item, targetKey)
          ? { ...item, visibility: !item.visibility }
          : item
      ),
    })),

  removeActiveIndicator: (targetKey) =>
    set((s) => ({
      activeIndicators: s.activeIndicators.filter(
        (item) => !matchesInstance(item, targetKey)
      ),
      editingIndicatorId:
        s.editingIndicatorId === targetKey ? null : s.editingIndicatorId,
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

  duplicateDrawingLocal: (localId) => {
    const state = get();
    const source = state.drawings.find((d) => d.localId === localId);
    if (!source) return null;
    const offset = 0.03;
    const dup: ChartDrawingItem = {
      localId: `drw-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
      drawingType: source.drawingType,
      data: {
        ...source.data,
        locked: false,
        x1: Math.min(0.96, source.data.x1 + offset),
        y1: Math.min(0.96, source.data.y1 + offset),
        x2: Math.min(0.98, source.data.x2 + offset),
        y2: Math.min(0.98, source.data.y2 + offset),
        points: source.data.points?.map((p) => ({
          x: Math.min(0.98, p.x + offset),
          y: Math.min(0.98, p.y + offset),
        })),
      },
    };
    set({
      undoStack: [...state.undoStack.slice(-29), state.drawings],
      redoStack: [],
      drawings: [...state.drawings, dup],
      selectedDrawingId: dup.localId,
    });
    return dup;
  },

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
