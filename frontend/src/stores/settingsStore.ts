import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { AgentPersonality } from '@/types';

interface SettingsStore {
  // User preferences
  showThinkingLog: boolean;
  showToolCalls: boolean;
  autoScrollActivity: boolean;
  compactMode: boolean;

  // Cached data
  personalities: AgentPersonality[];

  // Actions
  toggleThinkingLog: () => void;
  toggleToolCalls: () => void;
  toggleAutoScroll: () => void;
  toggleCompactMode: () => void;
  setPersonalities: (personalities: AgentPersonality[]) => void;
}

export const useSettingsStore = create<SettingsStore>()(
  persist(
    (set) => ({
      showThinkingLog: true,
      showToolCalls: true,
      autoScrollActivity: true,
      compactMode: false,
      personalities: [],

      toggleThinkingLog: () =>
        set((state) => ({ showThinkingLog: !state.showThinkingLog })),

      toggleToolCalls: () =>
        set((state) => ({ showToolCalls: !state.showToolCalls })),

      toggleAutoScroll: () =>
        set((state) => ({ autoScrollActivity: !state.autoScrollActivity })),

      toggleCompactMode: () =>
        set((state) => ({ compactMode: !state.compactMode })),

      setPersonalities: (personalities) => set({ personalities }),
    }),
    {
      name: 'agent-arena-settings',
      partialize: (state) => ({
        showThinkingLog: state.showThinkingLog,
        showToolCalls: state.showToolCalls,
        autoScrollActivity: state.autoScrollActivity,
        compactMode: state.compactMode,
      }),
    }
  )
);
