import { useState, useEffect } from 'react';
import {
  X,
  Brain,
  Wrench,
  Search,
  MessageSquare,
  ChevronDown,
  ChevronRight,
  Star,
  ThumbsUp,
  ExternalLink,
  Loader2,
} from 'lucide-react';
import { cn, getPersonalityColor, getPersonalityIcon, formatTimestamp } from '@/lib/utils';
import { agentsApi } from '@/utils/api';
import ReactMarkdown from 'react-markdown';

interface AgentRoundDetail {
  round_number: number;
  started_at: string | null;
  completed_at: string | null;
  response: string;
  sources: { title: string; url: string }[];
  thinking_log: { thought: string; timestamp: string }[];
  tool_calls: { tool_name: string; input: Record<string, unknown>; output: string | null; timestamp: string }[];
  confidence: number;
}

interface AgentDetail {
  agent_id: string;
  agent_name: string;
  personality: string;
  status: string;
  rounds: AgentRoundDetail[];
  ranking: { rank: number; score: number; votes_received: number } | null;
  debate_summary: string | null;
}

interface AgentDetailModalProps {
  debateId: string;
  agentId: string;
  onClose: () => void;
}

export function AgentDetailModal({ debateId, agentId, onClose }: AgentDetailModalProps) {
  const [detail, setDetail] = useState<AgentDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedRounds, setExpandedRounds] = useState<Set<number>>(new Set());

  useEffect(() => {
    async function fetchDetail() {
      try {
        setLoading(true);
        const data = await agentsApi.getAgentDetail(debateId, agentId) as AgentDetail;
        setDetail(data);
        // Auto-expand all rounds
        if (data.rounds.length > 0) {
          setExpandedRounds(new Set(data.rounds.map((r) => r.round_number)));
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to load agent detail');
      } finally {
        setLoading(false);
      }
    }

    fetchDetail();
  }, [debateId, agentId]);

  const toggleRound = (roundNum: number) => {
    setExpandedRounds((prev) => {
      const next = new Set(prev);
      if (next.has(roundNum)) {
        next.delete(roundNum);
      } else {
        next.add(roundNum);
      }
      return next;
    });
  };

  // Close on escape key
  useEffect(() => {
    const handleEscape = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleEscape);
    return () => window.removeEventListener('keydown', handleEscape);
  }, [onClose]);

  const personalityColor = detail ? getPersonalityColor(detail.personality) : '#6B7280';
  const personalityIcon = detail ? getPersonalityIcon(detail.personality) : '';

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      {/* Backdrop */}
      <div className="absolute inset-0 bg-black/70 backdrop-blur-sm" onClick={onClose} />

      {/* Modal */}
      <div className="relative w-full max-w-4xl max-h-[90vh] bg-gray-900 rounded-2xl border border-gray-700 overflow-hidden flex flex-col mx-4">
        {/* Header */}
        <div
          className="px-6 py-4 border-b border-gray-800 flex items-center justify-between shrink-0"
          style={{ backgroundColor: `${personalityColor}15` }}
        >
          <div className="flex items-center gap-3">
            {detail && (
              <>
                <span className="text-3xl">{personalityIcon}</span>
                <div>
                  <h2 className="text-xl font-bold text-white">{detail.agent_name}</h2>
                  <span className="text-sm text-gray-400 capitalize">
                    {detail.personality.replace('_', ' ')} Agent
                  </span>
                </div>
              </>
            )}
          </div>
          <div className="flex items-center gap-4">
            {detail?.ranking && (
              <div className="flex items-center gap-3 text-sm">
                <div className="flex items-center gap-1">
                  <Star size={14} className="text-yellow-400" />
                  <span className="text-gray-300">{detail.ranking.score.toFixed(1)} pts</span>
                </div>
                <div className="flex items-center gap-1">
                  <ThumbsUp size={14} className="text-blue-400" />
                  <span className="text-gray-300">{detail.ranking.votes_received} votes</span>
                </div>
                <div
                  className={cn(
                    'px-2 py-0.5 rounded-full text-xs font-bold',
                    detail.ranking.rank === 1 && 'bg-yellow-400/20 text-yellow-400',
                    detail.ranking.rank === 2 && 'bg-gray-400/20 text-gray-300',
                    detail.ranking.rank === 3 && 'bg-amber-600/20 text-amber-500',
                    detail.ranking.rank > 3 && 'bg-gray-700 text-gray-400'
                  )}
                >
                  Rank #{detail.ranking.rank}
                </div>
              </div>
            )}
            <button
              onClick={onClose}
              className="p-2 rounded-lg bg-gray-800 text-gray-400 hover:text-white hover:bg-gray-700 transition-colors"
            >
              <X size={20} />
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6">
          {loading && (
            <div className="flex items-center justify-center py-20">
              <Loader2 size={32} className="text-blue-400 animate-spin" />
              <span className="ml-3 text-gray-400">Loading agent detail...</span>
            </div>
          )}

          {error && (
            <div className="text-center py-20">
              <p className="text-red-400">{error}</p>
            </div>
          )}

          {detail && !loading && (
            <div className="space-y-6">
              {/* Rounds */}
              {detail.rounds.map((round) => (
                <div
                  key={round.round_number}
                  className="border border-gray-800 rounded-xl overflow-hidden"
                >
                  {/* Round Header */}
                  <button
                    onClick={() => toggleRound(round.round_number)}
                    className="w-full px-5 py-3 flex items-center justify-between bg-gray-800/50 hover:bg-gray-800 transition-colors"
                  >
                    <div className="flex items-center gap-3">
                      {expandedRounds.has(round.round_number) ? (
                        <ChevronDown size={18} className="text-gray-400" />
                      ) : (
                        <ChevronRight size={18} className="text-gray-400" />
                      )}
                      <span className="font-semibold text-white">
                        Round {round.round_number}
                      </span>
                      <span className="text-xs text-gray-500">
                        {round.thinking_log.length} thoughts, {round.tool_calls.length} tool calls, {round.sources.length} sources
                      </span>
                    </div>
                    <div className="flex items-center gap-2 text-xs text-gray-500">
                      <span>Confidence: {(round.confidence * 100).toFixed(0)}%</span>
                      {round.started_at && (
                        <span>{formatTimestamp(round.started_at)}</span>
                      )}
                    </div>
                  </button>

                  {/* Round Content */}
                  {expandedRounds.has(round.round_number) && (
                    <div className="p-5 space-y-4">
                      {/* Step-by-step flow */}
                      <div className="space-y-3">
                        {/* Build a chronological timeline from thinking and tool calls */}
                        {buildTimeline(round).map((item, idx) => (
                          <TimelineItem key={idx} item={item} personalityColor={personalityColor} />
                        ))}
                      </div>

                      {/* Final Response */}
                      <div className="mt-4 border-t border-gray-800 pt-4">
                        <div className="flex items-center gap-2 mb-3">
                          <MessageSquare size={16} className="text-green-400" />
                          <span className="font-semibold text-green-400">Final Response</span>
                        </div>
                        <div className="bg-gray-800/50 rounded-lg p-4 max-h-96 overflow-y-auto">
                          <div className="markdown-content text-sm text-gray-300 prose prose-invert prose-sm max-w-none">
                            <ReactMarkdown>{round.response}</ReactMarkdown>
                          </div>
                        </div>
                      </div>

                      {/* Sources */}
                      {round.sources.length > 0 && (
                        <div className="mt-3">
                          <div className="flex items-center gap-2 mb-2">
                            <ExternalLink size={14} className="text-blue-400" />
                            <span className="text-sm font-medium text-blue-400">
                              Sources ({round.sources.length})
                            </span>
                          </div>
                          <div className="flex flex-wrap gap-2">
                            {round.sources.map((source, idx) => (
                              <a
                                key={idx}
                                href={source.url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="text-xs bg-gray-800 text-blue-300 px-2 py-1 rounded hover:bg-gray-700 transition-colors truncate max-w-xs"
                                title={source.url}
                              >
                                {source.title || source.url.split('/').pop() || 'Source'}
                              </a>
                            ))}
                          </div>
                        </div>
                      )}
                    </div>
                  )}
                </div>
              ))}

              {detail.rounds.length === 0 && (
                <div className="text-center py-12 text-gray-500">
                  No rounds data available for this agent.
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

// Timeline item types
type TimelineItemType = 'thinking' | 'tool_call' | 'tool_result';

interface TimelineEntry {
  type: TimelineItemType;
  timestamp: string;
  thought?: string;
  tool_name?: string;
  tool_input?: Record<string, unknown>;
  tool_output?: string | null;
}

function buildTimeline(round: AgentRoundDetail): TimelineEntry[] {
  const items: TimelineEntry[] = [];

  // Add thinking steps
  for (const step of round.thinking_log) {
    items.push({
      type: 'thinking',
      timestamp: step.timestamp,
      thought: step.thought,
    });
  }

  // Add tool calls (with their results inline)
  for (const tc of round.tool_calls) {
    items.push({
      type: 'tool_call',
      timestamp: tc.timestamp,
      tool_name: tc.tool_name,
      tool_input: tc.input,
    });

    if (tc.output) {
      items.push({
        type: 'tool_result',
        timestamp: tc.timestamp,
        tool_name: tc.tool_name,
        tool_output: tc.output,
      });
    }
  }

  // Sort chronologically
  items.sort((a, b) => new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime());

  return items;
}

function TimelineItem({ item, personalityColor }: { item: TimelineEntry; personalityColor: string }) {
  const [expanded, setExpanded] = useState(false);

  if (item.type === 'thinking') {
    return (
      <div className="flex items-start gap-3 pl-2">
        <div className="mt-1 shrink-0">
          <Brain size={14} className="text-yellow-400" />
        </div>
        <div className="flex-1 min-w-0">
          <span className="text-xs text-yellow-400/70 font-medium">Thinking</span>
          <p className="text-sm text-gray-300 mt-0.5">{item.thought}</p>
        </div>
        <span className="text-xs text-gray-600 shrink-0">{formatTimestamp(item.timestamp)}</span>
      </div>
    );
  }

  if (item.type === 'tool_call') {
    const inputStr = JSON.stringify(item.tool_input, null, 2);
    const isLong = inputStr.length > 100;

    return (
      <div className="flex items-start gap-3 pl-2">
        <div className="mt-1 shrink-0">
          {item.tool_name?.includes('search') ? (
            <Search size={14} className="text-blue-400" />
          ) : (
            <Wrench size={14} className="text-blue-400" />
          )}
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2">
            <span className="text-xs font-medium" style={{ color: personalityColor }}>
              Tool: {item.tool_name}
            </span>
          </div>
          <div className="mt-1">
            <button
              onClick={() => setExpanded(!expanded)}
              className="text-xs text-gray-500 hover:text-gray-300 flex items-center gap-1"
            >
              {expanded ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
              Input {isLong ? '(click to expand)' : ''}
            </button>
            <pre
              className={cn(
                'text-xs text-gray-400 bg-gray-800/70 rounded px-2 py-1 mt-1 overflow-x-auto',
                !expanded && isLong && 'max-h-8 overflow-hidden'
              )}
            >
              {inputStr}
            </pre>
          </div>
        </div>
        <span className="text-xs text-gray-600 shrink-0">{formatTimestamp(item.timestamp)}</span>
      </div>
    );
  }

  if (item.type === 'tool_result') {
    const output = item.tool_output || 'No output';
    const isLong = output.length > 200;

    return (
      <div className="flex items-start gap-3 pl-8 border-l-2 border-gray-800 ml-4">
        <div className="flex-1 min-w-0">
          <span className="text-xs text-green-400/70 font-medium">Result from {item.tool_name}</span>
          <button
            onClick={() => setExpanded(!expanded)}
            className="block w-full text-left"
          >
            <pre
              className={cn(
                'text-xs text-gray-400 bg-gray-800/30 rounded px-2 py-1 mt-1 overflow-x-auto whitespace-pre-wrap',
                !expanded && isLong && 'max-h-20 overflow-hidden'
              )}
            >
              {output}
            </pre>
            {isLong && (
              <span className="text-xs text-gray-600 mt-1">
                {expanded ? 'Click to collapse' : `... ${output.length} chars (click to expand)`}
              </span>
            )}
          </button>
        </div>
      </div>
    );
  }

  return null;
}
