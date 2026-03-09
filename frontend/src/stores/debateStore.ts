import { create } from 'zustand';
import type {
  Debate,
  AgentState,
  Round,
  AgentRanking,
  ThinkingStep,
  ToolCall,
} from '@/types';

interface AgentActivity {
  thinkingLog: ThinkingStep[];
  toolCalls: ToolCall[];
  currentThought: string;
}

interface DebateStore {
  // Debate state
  debate: Debate | null;
  isLoading: boolean;
  error: string | null;

  // Real-time activity tracking per agent
  agentActivities: Record<string, AgentActivity>;

  // Actions
  setDebate: (debate: Debate | null) => void;
  updateDebateStatus: (status: Debate['status']) => void;
  updateAgentStatus: (agentId: string, status: AgentState['status']) => void;
  addRound: (round: Round) => void;
  setRankings: (rankings: AgentRanking[]) => void;

  // Activity tracking
  addThinking: (agentId: string, thought: string) => void;
  addToolCall: (agentId: string, toolCall: ToolCall) => void;
  updateToolResult: (agentId: string, toolName: string, result: string) => void;
  clearActivity: (agentId: string) => void;

  // Loading/Error
  setLoading: (loading: boolean) => void;
  setError: (error: string | null) => void;
  reset: () => void;
}

const initialActivity: AgentActivity = {
  thinkingLog: [],
  toolCalls: [],
  currentThought: '',
};

export const useDebateStore = create<DebateStore>((set) => ({
  debate: null,
  isLoading: false,
  error: null,
  agentActivities: {},

  setDebate: (debate) =>
    set((state) => {
      // Initialize activity tracking for all agents
      const activities: Record<string, AgentActivity> = {};
      if (debate) {
        debate.agents.forEach((agent) => {
          activities[agent.id] = state.agentActivities[agent.id] || { ...initialActivity };
        });
      }
      return { debate, agentActivities: activities };
    }),

  updateDebateStatus: (status) =>
    set((state) => ({
      debate: state.debate ? { ...state.debate, status } : null,
    })),

  updateAgentStatus: (agentId, status) =>
    set((state) => {
      if (!state.debate) return state;

      const agents = state.debate.agents.map((agent) =>
        agent.id === agentId ? { ...agent, status } : agent
      );

      return {
        debate: { ...state.debate, agents },
      };
    }),

  addRound: (round) =>
    set((state) => {
      if (!state.debate) return state;

      return {
        debate: {
          ...state.debate,
          rounds: [...state.debate.rounds, round],
          current_round: round.round_number,
        },
      };
    }),

  setRankings: (rankings) =>
    set((state) => ({
      debate: state.debate
        ? { ...state.debate, final_rankings: rankings, status: 'completed' }
        : null,
    })),

  addThinking: (agentId, thought) =>
    set((state) => {
      const activity = state.agentActivities[agentId] || { ...initialActivity };
      const step: ThinkingStep = {
        thought,
        timestamp: new Date().toISOString(),
      };

      return {
        agentActivities: {
          ...state.agentActivities,
          [agentId]: {
            ...activity,
            thinkingLog: [...activity.thinkingLog, step],
            currentThought: thought,
          },
        },
      };
    }),

  addToolCall: (agentId, toolCall) =>
    set((state) => {
      const activity = state.agentActivities[agentId] || { ...initialActivity };

      return {
        agentActivities: {
          ...state.agentActivities,
          [agentId]: {
            ...activity,
            toolCalls: [...activity.toolCalls, toolCall],
          },
        },
      };
    }),

  updateToolResult: (agentId, toolName, result) =>
    set((state) => {
      const activity = state.agentActivities[agentId];
      if (!activity) return state;

      const toolCalls = activity.toolCalls.map((tc) =>
        tc.tool_name === toolName && !tc.output
          ? { ...tc, output: result }
          : tc
      );

      return {
        agentActivities: {
          ...state.agentActivities,
          [agentId]: { ...activity, toolCalls },
        },
      };
    }),

  clearActivity: (agentId) =>
    set((state) => ({
      agentActivities: {
        ...state.agentActivities,
        [agentId]: { ...initialActivity },
      },
    })),

  setLoading: (isLoading) => set({ isLoading }),
  setError: (error) => set({ error }),

  reset: () =>
    set({
      debate: null,
      isLoading: false,
      error: null,
      agentActivities: {},
    }),
}));
