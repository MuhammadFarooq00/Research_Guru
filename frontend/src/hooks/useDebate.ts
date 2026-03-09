import { useState, useCallback } from 'react';
import { useDebateStore } from '@/stores/debateStore';
import { debateApi, agentsApi } from '@/utils/api';
import type { StartDebateRequest, Debate, Round } from '@/types';

export function useDebate() {
  const [isStarting, setIsStarting] = useState(false);
  const [isRunningRound, setIsRunningRound] = useState(false);
  const [isEnding, setIsEnding] = useState(false);

  const {
    debate,
    setDebate,
    addRound,
    setRankings,
    updateDebateStatus,
    setError,
    reset,
  } = useDebateStore();

  const startDebate = useCallback(
    async (request: StartDebateRequest) => {
      setIsStarting(true);
      setError(null);

      try {
        const response = await debateApi.start(request) as { debate_id: string; topic: string; agents: any[] };

        // Map response to Debate type
        const newDebate: Debate = {
          debate_id: response.debate_id,
          topic: response.topic,
          status: 'initializing',
          agent_count: request.agent_count,
          agents: response.agents,
          rounds: [],
          current_round: 0,
          final_rankings: [],
        };

        setDebate(newDebate);
        return response;
      } catch (error) {
        const message = error instanceof Error ? error.message : 'Failed to start debate';
        setError(message);
        throw error;
      } finally {
        setIsStarting(false);
      }
    },
    [setDebate, setError]
  );

  const runRound = useCallback(async () => {
    if (!debate) return null;

    setIsRunningRound(true);
    updateDebateStatus('active');

    try {
      const response = await debateApi.startRound(debate.debate_id) as { round_number: number; started_at: string; completed_at: string; responses: any[] };

      const round: Round = {
        round_number: response.round_number,
        started_at: response.started_at,
        completed_at: response.completed_at,
        responses: response.responses,
      };

      addRound(round);
      return round;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to run round';
      setError(message);
      throw error;
    } finally {
      setIsRunningRound(false);
    }
  }, [debate, addRound, updateDebateStatus, setError]);

  const autoRun = useCallback(
    async (numRounds: number = 3) => {
      if (!debate) return null;

      setIsRunningRound(true);
      updateDebateStatus('active');

      try {
        // Trigger background auto-run — returns immediately with status:"running"
        await debateApi.autoRun(debate.debate_id, numRounds);

        // Poll /status every 8 seconds until debate is completed
        const pollInterval = 8000;
        const maxPolls = 120; // max 16 minutes of polling
        let polls = 0;

        await new Promise<void>((resolve) => {
          const poll = async () => {
            polls++;
            try {
              const status = await debateApi.getStatus(debate.debate_id) as {
                status: string;
                current_round: number;
                agents: any[];
                rounds?: any[];
                final_rankings?: any[];
              };

              // Update live round count so UI shows progress
              setDebate({
                ...debate,
                status: status.status as any,
                current_round: status.current_round,
                agents: status.agents,
                rounds: status.rounds || debate.rounds,
              });

              if (status.status === 'completed') {
                // Rankings already set server-side — fetch via end-debate (idempotent)
                try {
                  const endResp = await debateApi.endDebate(debate.debate_id) as { rankings: any[] };
                  if (endResp.rankings?.length) setRankings(endResp.rankings);
                } catch {
                  // Already completed — rankings may have been set via WebSocket
                }
                updateDebateStatus('completed');
                resolve();
                return;
              }
            } catch {
              // Ignore transient poll errors
            }

            if (polls >= maxPolls) {
              resolve(); // Give up polling — user can still see partial results
              return;
            }

            setTimeout(poll, pollInterval);
          };

          // Start first poll after a short delay
          setTimeout(poll, pollInterval);
        });

        return { status: 'completed' };
      } catch (error) {
        const message = error instanceof Error ? error.message : 'Failed to auto-run debate';
        setError(message);
        throw error;
      } finally {
        setIsRunningRound(false);
      }
    },
    [debate, setDebate, addRound, setRankings, updateDebateStatus, setError]
  );

  const endDebate = useCallback(async () => {
    if (!debate) return null;

    setIsEnding(true);

    try {
      const response = await debateApi.endDebate(debate.debate_id) as { rankings: any[] };
      setRankings(response.rankings);
      updateDebateStatus('completed');
      return response;
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to end debate';
      setError(message);
      throw error;
    } finally {
      setIsEnding(false);
    }
  }, [debate, setRankings, updateDebateStatus, setError]);

  const cancelDebate = useCallback(async () => {
    if (!debate) return;

    try {
      await debateApi.cancel(debate.debate_id);
      updateDebateStatus('cancelled');
    } catch (error) {
      const message = error instanceof Error ? error.message : 'Failed to cancel debate';
      setError(message);
    }
  }, [debate, updateDebateStatus, setError]);

  const pauseAgent = useCallback(
    async (agentId: string) => {
      if (!debate) return;

      try {
        await agentsApi.pauseAgent(debate.debate_id, agentId);
      } catch (error) {
        console.error('Failed to pause agent:', error);
      }
    },
    [debate]
  );

  const resumeAgent = useCallback(
    async (agentId: string) => {
      if (!debate) return;

      try {
        await agentsApi.resumeAgent(debate.debate_id, agentId);
      } catch (error) {
        console.error('Failed to resume agent:', error);
      }
    },
    [debate]
  );

  const stopAgent = useCallback(
    async (agentId: string) => {
      if (!debate) return;

      try {
        await agentsApi.stopAgent(debate.debate_id, agentId);
      } catch (error) {
        console.error('Failed to stop agent:', error);
      }
    },
    [debate]
  );

  const refreshStatus = useCallback(async () => {
    if (!debate) return;

    try {
      const response = await debateApi.getStatus(debate.debate_id) as { status: string; current_round: number; agents: any[]; rounds?: any[] };
      // Update local state with server state
      setDebate({
        ...debate,
        status: response.status as 'initializing' | 'active' | 'paused' | 'completed' | 'cancelled',
        current_round: response.current_round,
        agents: response.agents,
        rounds: response.rounds || debate.rounds,
      });
    } catch (error) {
      console.error('Failed to refresh status:', error);
    }
  }, [debate, setDebate]);

  return {
    debate,
    isStarting,
    isRunningRound,
    isEnding,
    startDebate,
    runRound,
    autoRun,
    endDebate,
    cancelDebate,
    pauseAgent,
    resumeAgent,
    stopAgent,
    refreshStatus,
    reset,
  };
}
