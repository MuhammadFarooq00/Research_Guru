import { AgentCard } from './AgentCard';
import type { AgentState } from '@/types';

interface AgentGridProps {
  agents: AgentState[];
  onPauseAgent: (agentId: string) => void;
  onResumeAgent: (agentId: string) => void;
  onStopAgent: (agentId: string) => void;
  streamTokens?: Record<string, string>;  // Gap 5: streaming tokens per agent
}

export function AgentGrid({ agents, onPauseAgent, onResumeAgent, onStopAgent, streamTokens }: AgentGridProps) {
  // Determine grid columns based on agent count
  const getGridCols = (count: number) => {
    if (count <= 3) return 'grid-cols-1 md:grid-cols-3';
    if (count <= 4) return 'grid-cols-1 md:grid-cols-2 lg:grid-cols-4';
    if (count <= 6) return 'grid-cols-1 md:grid-cols-2 lg:grid-cols-3';
    return 'grid-cols-1 md:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4';
  };

  return (
    <div className={`grid ${getGridCols(agents.length)} gap-4 p-4`}>
      {agents.map((agent) => (
        <AgentCard
          key={agent.id}
          agent={agent}
          onPause={onPauseAgent}
          onResume={onResumeAgent}
          onStop={onStopAgent}
          streamToken={streamTokens?.[agent.id]}
        />
      ))}
    </div>
  );
}
