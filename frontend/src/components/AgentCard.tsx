import { useRef, useEffect } from 'react';
import { Pause, Play, StopCircle, Brain, Wrench, MessageSquare } from 'lucide-react';
import { cn, getPersonalityColor, getPersonalityIcon, getStatusColor, formatTimestamp } from '@/lib/utils';
import { useDebateStore } from '@/stores/debateStore';
import { useSettingsStore } from '@/stores/settingsStore';
import type { AgentState } from '@/types';

interface AgentCardProps {
  agent: AgentState;
  onPause: (agentId: string) => void;
  onResume: (agentId: string) => void;
  onStop: (agentId: string) => void;
  streamToken?: string;  // Gap 5: latest streaming token preview
}

export function AgentCard({ agent, onPause, onResume, onStop, streamToken }: AgentCardProps) {
  const activity = useDebateStore((state) => state.agentActivities[agent.id]);
  const { showThinkingLog, showToolCalls, autoScrollActivity } = useSettingsStore();
  const activityRef = useRef<HTMLDivElement>(null);

  const personalityColor = getPersonalityColor(agent.personality);
  const personalityIcon = getPersonalityIcon(agent.personality);

  // Auto-scroll activity log
  useEffect(() => {
    if (autoScrollActivity && activityRef.current) {
      activityRef.current.scrollTop = activityRef.current.scrollHeight;
    }
  }, [activity?.thinkingLog, activity?.toolCalls, autoScrollActivity]);

  const isActive = agent.status === 'researching' || agent.status === 'thinking' || agent.status === 'responding';
  const isPaused = agent.status === 'paused';
  const isStopped = agent.status === 'stopped';

  return (
    <div
      className={cn(
        'agent-card bg-gray-900 rounded-xl border overflow-hidden flex flex-col h-full',
        isActive && 'border-2',
        isStopped && 'opacity-50'
      )}
      style={{
        borderColor: isActive ? personalityColor : '#374151',
      }}
    >
      {/* Header */}
      <div
        className="px-4 py-3 flex items-center justify-between"
        style={{ backgroundColor: `${personalityColor}20` }}
      >
        <div className="flex items-center gap-2">
          <span className="text-2xl">{personalityIcon}</span>
          <div>
            <h3 className="font-semibold text-white">{agent.name}</h3>
            <span className="text-xs text-gray-400 capitalize">{agent.personality.replace('_', ' ')}</span>
          </div>
        </div>

        {/* Controls */}
        <div className="flex items-center gap-1">
          {!isStopped && (
            <>
              {isPaused ? (
                <button
                  onClick={() => onResume(agent.id)}
                  className="p-1.5 rounded-lg bg-green-500/20 text-green-400 hover:bg-green-500/30 transition-colors"
                  title="Resume"
                >
                  <Play size={16} />
                </button>
              ) : (
                <button
                  onClick={() => onPause(agent.id)}
                  className="p-1.5 rounded-lg bg-yellow-500/20 text-yellow-400 hover:bg-yellow-500/30 transition-colors"
                  title="Pause"
                >
                  <Pause size={16} />
                </button>
              )}
              <button
                onClick={() => onStop(agent.id)}
                className="p-1.5 rounded-lg bg-red-500/20 text-red-400 hover:bg-red-500/30 transition-colors"
                title="Stop"
              >
                <StopCircle size={16} />
              </button>
            </>
          )}
        </div>
      </div>

      {/* Status Bar */}
      <div className="px-4 py-2 bg-gray-800/50 flex items-center justify-between text-sm">
        <div className="flex items-center gap-2">
          <span
            className={cn(
              'w-2 h-2 rounded-full',
              isActive && 'animate-pulse'
            )}
            style={{ backgroundColor: isActive ? personalityColor : '#6B7280' }}
          />
          <span className={getStatusColor(agent.status)}>
            {agent.status.charAt(0).toUpperCase() + agent.status.slice(1)}
          </span>
        </div>
        <span className="text-gray-500">Round {agent.current_round}</span>
      </div>

      {/* Activity Log */}
      <div
        ref={activityRef}
        className="flex-1 overflow-y-auto p-4 space-y-3 min-h-[200px] max-h-[400px]"
      >
        {!activity || (activity.thinkingLog.length === 0 && activity.toolCalls.length === 0) ? (
          <div className="text-gray-500 text-sm text-center py-8">
            {isStopped ? 'Agent stopped' : 'Waiting for activity...'}
          </div>
        ) : (
          <>
            {/* Gap 5: Live streaming token preview */}
            {isActive && streamToken && (
              <div className="flex items-start gap-2 text-xs bg-blue-900/20 border border-blue-500/20 rounded-lg p-2 mb-1">
                <span className="text-blue-400 shrink-0 font-mono">LIVE</span>
                <span className="text-gray-400 truncate">{streamToken}...</span>
              </div>
            )}

            {/* Current Thought */}
            {isActive && activity.currentThought && (
              <div className="flex items-start gap-2 text-sm animate-thinking">
                <Brain size={16} className="text-yellow-400 mt-0.5 shrink-0" />
                <span className="text-gray-300">{activity.currentThought}</span>
              </div>
            )}

            {/* Thinking Log */}
            {showThinkingLog && activity.thinkingLog.slice(-5).map((step, idx) => (
              <div key={idx} className="flex items-start gap-2 text-sm">
                <MessageSquare size={14} className="text-gray-500 mt-0.5 shrink-0" />
                <div>
                  <span className="text-gray-400">{step.thought}</span>
                  <span className="text-gray-600 text-xs ml-2">
                    {formatTimestamp(step.timestamp)}
                  </span>
                </div>
              </div>
            ))}

            {/* Tool Calls */}
            {showToolCalls && activity.toolCalls.slice(-3).map((tc, idx) => (
              <div key={idx} className="tool-call">
                <div className="tool-call-header">
                  <Wrench size={14} className="text-blue-400" />
                  <span className="text-blue-400">{tc.tool_name}</span>
                  <span className="text-gray-500 text-xs">
                    {formatTimestamp(tc.timestamp)}
                  </span>
                </div>
                {tc.output && (
                  <div className="tool-call-content">
                    {tc.output.slice(0, 200)}
                    {tc.output.length > 200 && '...'}
                  </div>
                )}
              </div>
            ))}
          </>
        )}
      </div>
    </div>
  );
}
