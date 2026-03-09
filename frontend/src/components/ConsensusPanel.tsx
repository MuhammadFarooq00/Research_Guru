import { useState } from 'react';
import { CheckCircle, XCircle, Lightbulb, Target, RefreshCw, ChevronDown, ChevronUp } from 'lucide-react';
import { consensusApi } from '../utils/api';

interface ConsensusReport {
  debate_id: string;
  consensus_points: string[];
  disagreement_points: Array<{
    claim: string;
    supporters: string[];
    opponents: string[];
    evidence_quality: string;
  }>;
  unique_insights: Array<{
    agent: string;
    insight: string;
    importance: string;
  }>;
  overall_verdict: string;
  confidence_level: string;
  key_recommendation: string;
  round_number: number;
  agent_count: number;
  generated_at?: string;
}

interface ConsensusPanelProps {
  debateId: string;
  initialReport?: ConsensusReport | null;
}

const CONFIDENCE_COLORS: Record<string, string> = {
  high: 'text-green-400 bg-green-400/10 border-green-400/30',
  medium: 'text-yellow-400 bg-yellow-400/10 border-yellow-400/30',
  low: 'text-red-400 bg-red-400/10 border-red-400/30',
};

const IMPORTANCE_BADGES: Record<string, string> = {
  high: 'bg-red-500/20 text-red-300 border border-red-500/30',
  medium: 'bg-yellow-500/20 text-yellow-300 border border-yellow-500/30',
  low: 'bg-gray-500/20 text-gray-300 border border-gray-500/30',
};

export default function ConsensusPanel({ debateId, initialReport }: ConsensusPanelProps) {
  const [report, setReport] = useState<ConsensusReport | null>(initialReport || null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showDisagreements, setShowDisagreements] = useState(true);
  const [showInsights, setShowInsights] = useState(true);

  const loadConsensus = async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await consensusApi.get(debateId) as ConsensusReport;
      setReport(data);
    } catch (err: any) {
      setError(err.message || 'Failed to generate consensus report');
    } finally {
      setLoading(false);
    }
  };

  const confidenceClass = report ? CONFIDENCE_COLORS[report.confidence_level] || CONFIDENCE_COLORS.medium : '';

  return (
    <div className="bg-gray-900/50 border border-gray-700/50 rounded-xl overflow-hidden">
      {/* Header */}
      <div className="px-5 py-4 border-b border-gray-700/50 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg bg-purple-500/20 flex items-center justify-center">
            <Target className="w-4 h-4 text-purple-400" />
          </div>
          <div>
            <h3 className="text-sm font-semibold text-white">AI Consensus Analysis</h3>
            <p className="text-xs text-gray-400">
              {report
                ? `Based on ${report.agent_count} experts across ${report.round_number} round(s)`
                : 'Cross-agent agreement and disagreement detection'}
            </p>
          </div>
        </div>
        <button
          onClick={loadConsensus}
          disabled={loading}
          className="flex items-center gap-2 px-3 py-1.5 text-xs bg-purple-600/20 hover:bg-purple-600/30 text-purple-300 border border-purple-500/30 rounded-lg transition-colors disabled:opacity-50"
        >
          <RefreshCw className={`w-3 h-3 ${loading ? 'animate-spin' : ''}`} />
          {loading ? 'Analyzing...' : report ? 'Refresh' : 'Generate Report'}
        </button>
      </div>

      {error && (
        <div className="px-5 py-3 bg-red-500/10 border-b border-red-500/20 text-red-400 text-sm">
          {error}
        </div>
      )}

      {!report && !loading && !error && (
        <div className="px-5 py-10 text-center text-gray-500">
          <Target className="w-8 h-8 mx-auto mb-3 opacity-30" />
          <p className="text-sm">Run at least one research round, then click "Generate Report" to see consensus analysis.</p>
        </div>
      )}

      {loading && (
        <div className="px-5 py-10 text-center">
          <div className="w-8 h-8 border-2 border-purple-500 border-t-transparent rounded-full animate-spin mx-auto mb-3" />
          <p className="text-sm text-gray-400">AI is analyzing cross-agent consensus...</p>
        </div>
      )}

      {report && (
        <div className="p-5 space-y-5">
          {/* Overall Verdict */}
          <div className="bg-gradient-to-r from-purple-900/30 to-blue-900/20 border border-purple-500/20 rounded-xl p-4">
            <div className="flex items-start justify-between gap-3 mb-3">
              <h4 className="text-sm font-semibold text-purple-200 uppercase tracking-wider">Collective Verdict</h4>
              <span className={`text-xs px-2 py-0.5 rounded-full border font-medium capitalize ${confidenceClass}`}>
                {report.confidence_level} confidence
              </span>
            </div>
            <p className="text-sm text-gray-200 leading-relaxed">{report.overall_verdict}</p>
            {report.key_recommendation && (
              <div className="mt-3 pt-3 border-t border-purple-500/20">
                <p className="text-xs text-purple-300 font-medium mb-1">KEY RECOMMENDATION</p>
                <p className="text-sm text-white">{report.key_recommendation}</p>
              </div>
            )}
          </div>

          {/* Consensus Points */}
          {report.consensus_points.length > 0 && (
            <div>
              <div className="flex items-center gap-2 mb-3">
                <CheckCircle className="w-4 h-4 text-green-400" />
                <h4 className="text-sm font-semibold text-green-300">Points of Agreement</h4>
                <span className="text-xs bg-green-500/20 text-green-400 px-2 py-0.5 rounded-full">
                  {report.consensus_points.length}
                </span>
              </div>
              <ul className="space-y-2">
                {report.consensus_points.map((point, i) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-gray-300">
                    <span className="text-green-500 mt-0.5 shrink-0">•</span>
                    {point}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Disagreement Points */}
          {report.disagreement_points.length > 0 && (
            <div>
              <button
                onClick={() => setShowDisagreements(!showDisagreements)}
                className="flex items-center gap-2 mb-3 w-full text-left"
              >
                <XCircle className="w-4 h-4 text-red-400" />
                <h4 className="text-sm font-semibold text-red-300">Points of Disagreement</h4>
                <span className="text-xs bg-red-500/20 text-red-400 px-2 py-0.5 rounded-full">
                  {report.disagreement_points.length}
                </span>
                {showDisagreements ? <ChevronUp className="w-3 h-3 text-gray-500 ml-auto" /> : <ChevronDown className="w-3 h-3 text-gray-500 ml-auto" />}
              </button>
              {showDisagreements && (
                <div className="space-y-3">
                  {report.disagreement_points.map((item, i) => (
                    <div key={i} className="bg-red-900/10 border border-red-500/20 rounded-lg p-3">
                      <p className="text-sm text-white mb-2">{item.claim}</p>
                      <div className="flex gap-3 text-xs">
                        {item.supporters?.length > 0 && (
                          <span className="text-green-400">
                            For: {item.supporters.join(', ')}
                          </span>
                        )}
                        {item.opponents?.length > 0 && (
                          <span className="text-red-400">
                            Against: {item.opponents.join(', ')}
                          </span>
                        )}
                        {item.evidence_quality && (
                          <span className="text-gray-500 ml-auto">
                            Evidence: {item.evidence_quality}
                          </span>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {/* Unique Insights */}
          {report.unique_insights.length > 0 && (
            <div>
              <button
                onClick={() => setShowInsights(!showInsights)}
                className="flex items-center gap-2 mb-3 w-full text-left"
              >
                <Lightbulb className="w-4 h-4 text-yellow-400" />
                <h4 className="text-sm font-semibold text-yellow-300">Unique Insights</h4>
                <span className="text-xs bg-yellow-500/20 text-yellow-400 px-2 py-0.5 rounded-full">
                  {report.unique_insights.length}
                </span>
                {showInsights ? <ChevronUp className="w-3 h-3 text-gray-500 ml-auto" /> : <ChevronDown className="w-3 h-3 text-gray-500 ml-auto" />}
              </button>
              {showInsights && (
                <div className="space-y-2">
                  {report.unique_insights.map((item, i) => (
                    <div key={i} className="flex items-start gap-3 bg-yellow-900/10 border border-yellow-500/20 rounded-lg p-3">
                      <div className="flex-1">
                        <div className="flex items-center gap-2 mb-1">
                          <span className="text-xs text-yellow-300 font-medium">{item.agent}</span>
                          {item.importance && (
                            <span className={`text-xs px-1.5 py-0.5 rounded capitalize ${IMPORTANCE_BADGES[item.importance] || IMPORTANCE_BADGES.medium}`}>
                              {item.importance}
                            </span>
                          )}
                        </div>
                        <p className="text-sm text-gray-300">{item.insight}</p>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}

          {report.generated_at && (
            <p className="text-xs text-gray-600 text-right">
              Generated: {new Date(report.generated_at).toLocaleString()}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
