import { useState } from 'react';
import { MessageSquare, ChevronDown, ChevronUp, ArrowRight, CheckCircle, XCircle, Zap } from 'lucide-react';

interface ChallengeData {
  agree: string;
  challenge: string;
  missed: string;
}

interface Challenge {
  from_agent: string;
  from_personality: string;
  to_agent_id: string;
  challenge_data: ChallengeData;
  timestamp?: string;
}

interface AgentChallengesPanelProps {
  challenges: Challenge[];
  agentNames: Record<string, string>; // agent_id -> agent_name
}

const PERSONALITY_COLORS: Record<string, string> = {
  skeptic: 'text-red-400 border-red-500/30 bg-red-500/10',
  optimist: 'text-green-400 border-green-500/30 bg-green-500/10',
  analyst: 'text-blue-400 border-blue-500/30 bg-blue-500/10',
  historian: 'text-purple-400 border-purple-500/30 bg-purple-500/10',
  devils_advocate: 'text-orange-400 border-orange-500/30 bg-orange-500/10',
  synthesizer: 'text-cyan-400 border-cyan-500/30 bg-cyan-500/10',
  futurist: 'text-pink-400 border-pink-500/30 bg-pink-500/10',
};

function ChallengeCard({ challenge, toAgentName }: { challenge: Challenge; toAgentName: string }) {
  const [expanded, setExpanded] = useState(false);
  const colorClass = PERSONALITY_COLORS[challenge.from_personality] || 'text-gray-400 border-gray-500/30 bg-gray-500/10';

  return (
    <div className={`border rounded-xl p-3 ${colorClass}`}>
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between gap-2 text-left"
      >
        <div className="flex items-center gap-2 min-w-0">
          <MessageSquare className="w-3.5 h-3.5 shrink-0" />
          <span className="text-xs font-medium truncate">{challenge.from_agent}</span>
          <ArrowRight className="w-3 h-3 text-gray-500 shrink-0" />
          <span className="text-xs text-gray-400 truncate">{toAgentName}</span>
        </div>
        {expanded ? <ChevronUp className="w-3 h-3 shrink-0" /> : <ChevronDown className="w-3 h-3 shrink-0" />}
      </button>

      {expanded && challenge.challenge_data && (
        <div className="mt-3 space-y-2 border-t border-current/20 pt-3">
          {challenge.challenge_data.agree && (
            <div className="flex items-start gap-2">
              <CheckCircle className="w-3 h-3 text-green-400 mt-0.5 shrink-0" />
              <div>
                <span className="text-xs font-medium text-green-400">Agrees: </span>
                <span className="text-xs text-gray-300">{challenge.challenge_data.agree}</span>
              </div>
            </div>
          )}
          {challenge.challenge_data.challenge && (
            <div className="flex items-start gap-2">
              <XCircle className="w-3 h-3 text-red-400 mt-0.5 shrink-0" />
              <div>
                <span className="text-xs font-medium text-red-400">Challenges: </span>
                <span className="text-xs text-gray-300">{challenge.challenge_data.challenge}</span>
              </div>
            </div>
          )}
          {challenge.challenge_data.missed && (
            <div className="flex items-start gap-2">
              <Zap className="w-3 h-3 text-yellow-400 mt-0.5 shrink-0" />
              <div>
                <span className="text-xs font-medium text-yellow-400">Missed: </span>
                <span className="text-xs text-gray-300">{challenge.challenge_data.missed}</span>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}

export default function AgentChallengesPanel({ challenges, agentNames }: AgentChallengesPanelProps) {
  const [collapsed, setCollapsed] = useState(false);

  if (challenges.length === 0) return null;

  return (
    <div className="bg-gray-900/50 border border-gray-700/50 rounded-xl overflow-hidden">
      <button
        onClick={() => setCollapsed(!collapsed)}
        className="w-full px-5 py-3 flex items-center gap-3 border-b border-gray-700/50 hover:bg-gray-800/30 transition-colors"
      >
        <div className="w-7 h-7 rounded-lg bg-orange-500/20 flex items-center justify-center">
          <MessageSquare className="w-3.5 h-3.5 text-orange-400" />
        </div>
        <div className="flex-1 text-left">
          <h3 className="text-sm font-semibold text-white">Agent-to-Agent Challenges</h3>
          <p className="text-xs text-gray-400">{challenges.length} peer challenges generated</p>
        </div>
        {collapsed ? <ChevronDown className="w-4 h-4 text-gray-500" /> : <ChevronUp className="w-4 h-4 text-gray-500" />}
      </button>

      {!collapsed && (
        <div className="p-4 space-y-2 max-h-80 overflow-y-auto">
          {challenges.map((ch, i) => (
            <ChallengeCard
              key={i}
              challenge={ch}
              toAgentName={agentNames[ch.to_agent_id] || 'Unknown Agent'}
            />
          ))}
        </div>
      )}
    </div>
  );
}
