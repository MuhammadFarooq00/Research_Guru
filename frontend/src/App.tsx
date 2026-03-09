import { useState, useEffect, useCallback } from 'react';
import { Header } from '@/components/Header';
import { TopicInput } from '@/components/TopicInput';
import { DebateControls } from '@/components/DebateControls';
import { AgentGrid } from '@/components/AgentGrid';
import { VotingPanel } from '@/components/VotingPanel';
import ConsensusPanel from '@/components/ConsensusPanel';
import FeedbackWidget from '@/components/FeedbackWidget';
import AgentChallengesPanel from '@/components/AgentChallengesPanel';
import { useDebate } from '@/hooks/useDebate';
import { useWebSocket } from '@/hooks/useWebSocket';
import { useSettingsStore } from '@/stores/settingsStore';
import { agentsApi, exportApi } from '@/utils/api';
import type { AgentPersonality } from '@/types';

interface Challenge {
  from_agent: string;
  from_personality: string;
  to_agent_id: string;
  challenge_data: {
    agree: string;
    challenge: string;
    missed: string;
  };
}

function App() {
  const [personalities, setPersonalities] = useState<AgentPersonality[]>([]);
  const [loadingPersonalities, setLoadingPersonalities] = useState(true);
  const [challenges, setChallenges] = useState<Challenge[]>([]);
  const [streamTokens, setStreamTokens] = useState<Record<string, string>>({});
  const [consensusReport, setConsensusReport] = useState<any>(null);

  const {
    debate,
    isStarting,
    isRunningRound,
    isEnding,
    startDebate,
    runRound,
    autoRun,
    endDebate,
    pauseAgent,
    resumeAgent,
    stopAgent,
    reset,
  } = useDebate();

  // WebSocket connection with handlers for all new event types
  const { isConnected } = useWebSocket({
    debateId: debate?.debate_id || '',
    onConnect: () => console.log('WebSocket connected'),
    onDisconnect: () => console.log('WebSocket disconnected'),
    onMessage: (event: any) => {
      const { type, data } = event;

      // Gap 5: Streaming tokens
      if (type === 'stream_token' && data?.agent_id && data?.token) {
        setStreamTokens(prev => ({
          ...prev,
          [data.agent_id]: data.token,
        }));
      }

      // Gap 7: Agent-to-agent challenges
      if (type === 'agent_challenge' && data?.challenge) {
        setChallenges(prev => [...prev, {
          from_agent: data.challenge.from_agent || 'Unknown',
          from_personality: data.challenge.from_personality || '',
          to_agent_id: data.to_agent_id || '',
          challenge_data: data.challenge.challenge_data || {},
        }]);
      }

      // Gap 2: Consensus report
      if (type === 'consensus_report' && data?.report) {
        setConsensusReport(data.report);
      }
    },
  });

  // Build a map of agent_id -> agent_name for challenge display
  const agentNames: Record<string, string> = {};
  if (debate?.agents) {
    debate.agents.forEach((a: any) => {
      agentNames[a.id] = a.name;
    });
  }

  // Load personalities on mount
  useEffect(() => {
    async function loadPersonalities() {
      try {
        const data = await agentsApi.getPersonalities() as AgentPersonality[];
        setPersonalities(data);
        useSettingsStore.getState().setPersonalities(data);
      } catch (error) {
        console.error('Failed to load personalities:', error);
      } finally {
        setLoadingPersonalities(false);
      }
    }
    loadPersonalities();
  }, []);

  // Reset challenges when a new debate starts
  useEffect(() => {
    if (!debate) {
      setChallenges([]);
      setStreamTokens({});
      setConsensusReport(null);
    }
  }, [debate?.debate_id]);

  const handleStartDebate = useCallback(
    async (data: {
      topic: string;
      agentCount: number;
      selectedPersonalities: string[];
      documentIds: string[];
      useProductionModel: boolean;
    }) => {
      try {
        await startDebate({
          topic: data.topic,
          agent_count: data.agentCount,
          agent_personalities:
            data.selectedPersonalities.length > 0
              ? data.selectedPersonalities
              : undefined,
          document_ids: data.documentIds.length > 0 ? data.documentIds : undefined,
          use_production_model: data.useProductionModel,
        });
      } catch (error) {
        console.error('Failed to start research:', error);
      }
    },
    [startDebate]
  );

  // Export handlers
  const handleExportPdf = useCallback(async () => {
    if (!debate) return;
    try {
      const blob = await exportApi.getPdf(debate.debate_id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `research_report_${debate.debate_id}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      console.error('PDF export failed:', error);
    }
  }, [debate]);

  const handleExportJson = useCallback(async () => {
    if (!debate) return;
    try {
      const blob = await exportApi.getJson(debate.debate_id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `research_${debate.debate_id}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Export failed:', error);
    }
  }, [debate]);

  const handleExportMarkdown = useCallback(async () => {
    if (!debate) return;
    try {
      const blob = await exportApi.getMarkdown(debate.debate_id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `research_${debate.debate_id}.md`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (error) {
      console.error('Export failed:', error);
    }
  }, [debate]);

  // Loading state
  if (loadingPersonalities) {
    return (
      <div className="min-h-screen bg-gray-950 flex items-center justify-center">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-blue-500/30 border-t-blue-500 rounded-full animate-spin mx-auto mb-4" />
          <p className="text-gray-400">Loading ResearchIQ...</p>
        </div>
      </div>
    );
  }

  // No research started - show topic input
  if (!debate) {
    return (
      <div className="min-h-screen bg-gray-950">
        <Header />
        <main className="py-10">
          <div className="text-center mb-10">
            <h2 className="text-4xl font-bold text-white mb-3">
              What do you want to research?
            </h2>
            <p className="text-gray-400 max-w-xl mx-auto leading-relaxed">
              Ask any complex question. A panel of AI expert researchers will investigate it
              from multiple angles with live web data and give you a ranked, sourced analysis.
            </p>
          </div>
          <TopicInput
            personalities={personalities}
            onStart={handleStartDebate}
            isLoading={isStarting}
          />
        </main>
      </div>
    );
  }

  // Research completed - show results
  if (debate.status === 'completed' && debate.final_rankings.length > 0) {
    return (
      <div className="min-h-screen bg-gray-950">
        <Header debateTopic={debate.topic} />
        <DebateControls
          debateId={debate.debate_id}
          currentRound={debate.current_round}
          status={debate.status}
          isRunningRound={isRunningRound}
          isEnding={isEnding}
          onStartRound={runRound}
          onAutoRun={autoRun}
          onEndDebate={endDebate}
          onExportJson={handleExportJson}
          onExportMarkdown={handleExportMarkdown}
          onExportPdf={handleExportPdf}
        />
        <main className="max-w-7xl mx-auto px-4 pb-16">
          {/* Main Results */}
          <VotingPanel
            rankings={debate.final_rankings}
            topic={debate.topic}
            debateId={debate.debate_id}
          />

          {/* Gap 2: Consensus Analysis */}
          <div className="mt-6">
            <ConsensusPanel
              debateId={debate.debate_id}
              initialReport={consensusReport}
            />
          </div>

          {/* Gap 7: Agent Challenges */}
          {challenges.length > 0 && (
            <div className="mt-6">
              <AgentChallengesPanel
                challenges={challenges}
                agentNames={agentNames}
              />
            </div>
          )}

          {/* Gap 9: Overall Feedback */}
          <div className="mt-6">
            <FeedbackWidget
              debateId={debate.debate_id}
            />
          </div>

          <div className="text-center py-8 border-t border-gray-800 mt-8">
            <p className="text-gray-500 text-sm mb-4">Ready to research another question?</p>
            <button
              onClick={reset}
              className="px-6 py-3 bg-blue-500 text-white rounded-xl hover:bg-blue-600 transition-colors font-medium"
            >
              New Research Session
            </button>
          </div>
        </main>
      </div>
    );
  }

  // Active research - show agent grid with real-time panels
  return (
    <div className="min-h-screen bg-gray-950 flex flex-col">
      <Header isConnected={isConnected} debateTopic={debate.topic} />
      <DebateControls
        debateId={debate.debate_id}
        currentRound={debate.current_round}
        status={debate.status}
        isRunningRound={isRunningRound}
        isEnding={isEnding}
        onStartRound={runRound}
        onAutoRun={autoRun}
        onEndDebate={endDebate}
        onExportJson={handleExportJson}
        onExportMarkdown={handleExportMarkdown}
        onExportPdf={handleExportPdf}
      />
      <main className="flex-1 overflow-auto">
        <div className="max-w-7xl mx-auto px-4 py-6 space-y-6">
          {/* Agent Grid with streaming tokens */}
          <AgentGrid
            agents={debate.agents}
            onPauseAgent={pauseAgent}
            onResumeAgent={resumeAgent}
            onStopAgent={stopAgent}
            streamTokens={streamTokens}
          />

          {/* Gap 7: Real-time challenges panel (shows during active research) */}
          {challenges.length > 0 && (
            <AgentChallengesPanel
              challenges={challenges}
              agentNames={agentNames}
            />
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
