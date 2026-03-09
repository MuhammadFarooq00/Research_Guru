import { useState } from 'react';
import {
  Trophy, Medal, Award, Star, ThumbsUp, Eye,
  CheckCircle2, AlertTriangle, TrendingUp, Lightbulb,
  ChevronDown, ChevronUp, ExternalLink
} from 'lucide-react';
import { cn, getPersonalityColor, getPersonalityIcon } from '@/lib/utils';
import ReactMarkdown from 'react-markdown';
import { AgentDetailModal } from './AgentDetailModal';
import type { AgentRanking } from '@/types';

interface VotingPanelProps {
  rankings: AgentRanking[];
  topic: string;
  debateId: string;
}

function extractKeyPoints(text: string): string[] {
  const lines = text.split('\n').filter(l => l.trim());
  const bullets = lines
    .filter(l => l.trim().startsWith('-') || l.trim().startsWith('•') || l.trim().startsWith('*'))
    .map(l => l.replace(/^[-•*]\s*/, '').trim())
    .filter(l => l.length > 20 && l.length < 200)
    .slice(0, 3);
  return bullets;
}

export function VotingPanel({ rankings, topic, debateId }: VotingPanelProps) {
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>(null);
  const [expandedAgent, setExpandedAgent] = useState<string | null>(rankings[0]?.agent_id || null);

  const getRankIcon = (rank: number) => {
    switch (rank) {
      case 1: return <Trophy size={22} className="text-yellow-400" />;
      case 2: return <Medal size={22} className="text-gray-300" />;
      case 3: return <Award size={22} className="text-amber-500" />;
      default: return <span className="text-gray-500 font-bold text-sm">#{rank}</span>;
    }
  };

  const getRankBorder = (rank: number) => {
    switch (rank) {
      case 1: return 'border-yellow-400/50 bg-yellow-400/5';
      case 2: return 'border-gray-400/40 bg-gray-400/5';
      case 3: return 'border-amber-500/40 bg-amber-500/5';
      default: return 'border-gray-700 bg-gray-800/30';
    }
  };

  const winner = rankings[0];

  return (
    <div className="max-w-5xl mx-auto px-4 py-8 space-y-8">

      {/* Research Complete Header */}
      <div className="text-center">
        <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-green-500/10 border border-green-500/20 text-green-400 text-sm font-medium mb-4">
          <CheckCircle2 size={14} />
          Research Complete
        </div>
        <h2 className="text-3xl font-bold text-white mb-2">Expert Analysis Results</h2>
        <p className="text-gray-400 max-w-2xl mx-auto text-sm leading-relaxed">
          {topic}
        </p>
      </div>

      {/* Winner Spotlight */}
      {winner && (
        <div className="relative rounded-2xl border border-yellow-400/30 bg-gradient-to-br from-yellow-400/5 to-amber-500/5 p-6 overflow-hidden">
          <div className="absolute top-0 right-0 w-48 h-48 bg-yellow-400/5 rounded-full blur-3xl -translate-y-1/2 translate-x-1/2" />
          <div className="relative">
            <div className="flex items-start gap-4">
              <div className="flex flex-col items-center gap-1">
                <Trophy size={32} className="text-yellow-400" />
                <span className="text-xs text-yellow-400/60 font-medium">TOP EXPERT</span>
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-3 mb-2">
                  <span className="text-3xl">{getPersonalityIcon(winner.personality)}</span>
                  <div>
                    <h3 className="text-xl font-bold text-white">{winner.agent_name}</h3>
                    <div className="flex items-center gap-3 mt-0.5">
                      <span className="text-sm text-yellow-400">{winner.score.toFixed(1)} pts</span>
                      <span className="text-gray-600">·</span>
                      <span className="text-sm text-gray-400">{winner.votes_received} votes</span>
                    </div>
                  </div>
                </div>

                {/* Key points from winner */}
                {winner.final_response && (() => {
                  const pts = extractKeyPoints(winner.final_response);
                  if (pts.length === 0) return null;
                  return (
                    <div className="mt-3 space-y-1.5">
                      {pts.map((pt, i) => (
                        <div key={i} className="flex items-start gap-2">
                          <Lightbulb size={13} className="text-yellow-400 mt-0.5 shrink-0" />
                          <span className="text-sm text-gray-300">{pt}</span>
                        </div>
                      ))}
                    </div>
                  );
                })()}

                <button
                  onClick={() => setSelectedAgentId(winner.agent_id)}
                  className="mt-4 flex items-center gap-2 px-4 py-2 bg-yellow-400/10 border border-yellow-400/20 text-yellow-400 rounded-lg hover:bg-yellow-400/20 transition-colors text-sm font-medium"
                >
                  <Eye size={14} />
                  View Full Research
                  <ExternalLink size={12} />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Score Overview Grid */}
      {rankings.length >= 3 && (
        <div className="grid grid-cols-3 gap-3">
          {rankings.slice(0, 3).map((r, idx) => (
            <div
              key={r.agent_id}
              className={cn(
                'rounded-xl border p-4 text-center',
                idx === 0 ? 'border-yellow-400/40 bg-yellow-400/5' :
                idx === 1 ? 'border-gray-400/30 bg-gray-800/30' :
                'border-amber-500/30 bg-amber-500/5'
              )}
            >
              <div className="text-2xl mb-1">{getPersonalityIcon(r.personality)}</div>
              <div className="text-xs text-gray-500 mb-1">#{r.rank}</div>
              <div className="text-sm font-semibold text-white">{r.agent_name}</div>
              <div className={cn(
                'text-lg font-bold mt-1',
                idx === 0 ? 'text-yellow-400' : idx === 1 ? 'text-gray-300' : 'text-amber-500'
              )}>
                {r.score.toFixed(1)}
              </div>
              <div className="text-xs text-gray-500">pts</div>
            </div>
          ))}
        </div>
      )}

      {/* Research Perspective Themes */}
      <div className="bg-gray-900 border border-gray-800 rounded-2xl p-5">
        <div className="flex items-center gap-2 mb-4">
          <TrendingUp size={16} className="text-blue-400" />
          <h3 className="text-sm font-semibold text-white uppercase tracking-wider">Research Perspectives</h3>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {rankings.map((r) => {
            const color = getPersonalityColor(r.personality);
            return (
              <div
                key={r.agent_id}
                className="flex items-start gap-3 p-3 rounded-xl bg-gray-800/40 border border-gray-700/50"
              >
                <span
                  className="w-8 h-8 rounded-lg flex items-center justify-center text-base shrink-0"
                  style={{ backgroundColor: `${color}20`, border: `1px solid ${color}40` }}
                >
                  {getPersonalityIcon(r.personality)}
                </span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-medium text-white truncate">{r.agent_name}</span>
                    <span className="text-xs text-gray-500 shrink-0">#{r.rank}</span>
                  </div>
                  {r.final_response && (
                    <p className="text-xs text-gray-400 mt-0.5 line-clamp-2">
                      {r.final_response.replace(/#{1,6}\s/g, '').slice(0, 120)}...
                    </p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Full Rankings with Expandable Responses */}
      <div>
        <div className="flex items-center gap-2 mb-4">
          <h3 className="text-lg font-semibold text-white">Expert Reports</h3>
          <span className="text-xs text-gray-500 bg-gray-800 px-2 py-0.5 rounded-full">{rankings.length} experts</span>
        </div>

        <div className="space-y-3">
          {rankings.map((ranking) => {
            const isExpanded = expandedAgent === ranking.agent_id;
            const color = getPersonalityColor(ranking.personality);
            return (
              <div
                key={ranking.agent_id}
                className={cn('rounded-xl border transition-all', getRankBorder(ranking.rank))}
              >
                {/* Header row */}
                <div className="flex items-center gap-3 p-4">
                  <div className="w-9 h-9 rounded-full bg-gray-800 flex items-center justify-center shrink-0">
                    {getRankIcon(ranking.rank)}
                  </div>

                  <span className="text-2xl">{getPersonalityIcon(ranking.personality)}</span>

                  <div className="flex-1 min-w-0">
                    <div className="flex items-center gap-2">
                      <h4 className="font-semibold text-white text-sm">{ranking.agent_name}</h4>
                      <span
                        className="text-xs px-2 py-0.5 rounded-full font-medium"
                        style={{ backgroundColor: `${color}20`, color }}
                      >
                        {ranking.personality.replace('_', ' ')}
                      </span>
                    </div>
                    <div className="flex items-center gap-3 mt-0.5">
                      <span className="flex items-center gap-1 text-xs text-gray-400">
                        <Star size={11} className="text-yellow-400" />
                        {ranking.score.toFixed(1)} pts
                      </span>
                      <span className="flex items-center gap-1 text-xs text-gray-400">
                        <ThumbsUp size={11} className="text-blue-400" />
                        {ranking.votes_received} votes
                      </span>
                    </div>
                  </div>

                  <div className="flex items-center gap-2">
                    <button
                      onClick={() => setSelectedAgentId(ranking.agent_id)}
                      className="flex items-center gap-1 px-2.5 py-1.5 bg-blue-500/10 text-blue-400 rounded-lg hover:bg-blue-500/20 transition-colors text-xs font-medium"
                    >
                      <Eye size={12} />
                      Full Detail
                    </button>
                    <button
                      onClick={() => setExpandedAgent(isExpanded ? null : ranking.agent_id)}
                      className="p-1.5 text-gray-500 hover:text-gray-300 transition-colors"
                    >
                      {isExpanded ? <ChevronUp size={16} /> : <ChevronDown size={16} />}
                    </button>
                  </div>
                </div>

                {/* Expanded response */}
                {isExpanded && ranking.final_response && (
                  <div className="border-t border-gray-700/50 px-4 pb-4 pt-3">
                    <div className="prose prose-sm prose-invert max-w-none max-h-80 overflow-y-auto scrollbar-thin scrollbar-thumb-gray-700">
                      <ReactMarkdown>{ranking.final_response}</ReactMarkdown>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Caveats / What to consider */}
      <div className="bg-amber-500/5 border border-amber-500/20 rounded-2xl p-5">
        <div className="flex items-start gap-3">
          <AlertTriangle size={18} className="text-amber-400 shrink-0 mt-0.5" />
          <div>
            <p className="text-sm font-semibold text-amber-300 mb-1">Research Disclaimer</p>
            <p className="text-xs text-gray-400 leading-relaxed">
              This analysis was generated by AI agents using real-time web search data. While the agents cite sources and use current data,
              always verify critical decisions with qualified human experts. Rankings reflect the quality of reasoning and evidence, not financial advice.
            </p>
          </div>
        </div>
      </div>

      {/* Agent Detail Modal */}
      {selectedAgentId && (
        <AgentDetailModal
          debateId={debateId}
          agentId={selectedAgentId}
          onClose={() => setSelectedAgentId(null)}
        />
      )}
    </div>
  );
}
