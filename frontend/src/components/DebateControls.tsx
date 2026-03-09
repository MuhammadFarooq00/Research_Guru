import { Play, Square, Download, Eye, EyeOff, Zap, FileText } from 'lucide-react';
import { cn } from '@/lib/utils';
import { useSettingsStore } from '@/stores/settingsStore';

interface DebateControlsProps {
  debateId: string;
  currentRound: number;
  status: string;
  isRunningRound: boolean;
  isEnding: boolean;
  onStartRound: () => void;
  onAutoRun?: (numRounds: number) => void;
  onEndDebate: () => void;
  onExportJson: () => void;
  onExportMarkdown: () => void;
  onExportPdf?: () => void;
}

export function DebateControls({
  debateId: _debateId,
  currentRound,
  status,
  isRunningRound,
  isEnding,
  onStartRound,
  onAutoRun,
  onEndDebate,
  onExportJson,
  onExportMarkdown,
  onExportPdf,
}: DebateControlsProps) {
  const {
    showThinkingLog,
    showToolCalls,
    toggleThinkingLog,
    toggleToolCalls,
  } = useSettingsStore();

  const isCompleted = status === 'completed';
  const isCancelled = status === 'cancelled';
  const isBusy = isRunningRound || isEnding;
  const canRunRound = !isCompleted && !isCancelled && !isBusy;
  // Finish & Rank: only enabled after at least one round AND nothing is currently running
  const canEnd = !isCompleted && !isCancelled && !isBusy && currentRound > 0;
  const canAutoRun = !isCompleted && !isCancelled && !isBusy;
  // Exports only available once research is fully completed
  const canExport = isCompleted;

  return (
    <div className="bg-gray-900 border-b border-gray-800 px-6 py-4">
      <div className="flex items-center justify-between flex-wrap gap-4">
        {/* Left: Round info and main controls */}
        <div className="flex items-center gap-4">
          {/* Round Counter */}
          <div className="bg-gray-800 rounded-lg px-4 py-2">
            <span className="text-gray-400 text-sm">Round</span>
            <span className="ml-2 text-2xl font-bold text-white">{currentRound}</span>
          </div>

          {/* Status */}
          <div
            className={cn(
              'px-3 py-1 rounded-full text-sm font-medium',
              status === 'active' && 'bg-green-500/20 text-green-400',
              status === 'initializing' && 'bg-blue-500/20 text-blue-400',
              status === 'completed' && 'bg-purple-500/20 text-purple-400',
              status === 'cancelled' && 'bg-red-500/20 text-red-400',
              status === 'paused' && 'bg-yellow-500/20 text-yellow-400'
            )}
          >
            {status.charAt(0).toUpperCase() + status.slice(1)}
          </div>

          {/* Main Control Buttons */}
          <div className="flex items-center gap-2">
            <button
              onClick={onStartRound}
              disabled={!canRunRound}
              className={cn(
                'flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-colors',
                canRunRound
                  ? 'bg-blue-500 text-white hover:bg-blue-600'
                  : 'bg-gray-700 text-gray-500 cursor-not-allowed'
              )}
            >
              {isRunningRound ? (
                <>
                  <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                  Researching...
                </>
              ) : (
                <>
                  <Play size={18} />
                  {currentRound === 0 ? 'Start Research' : 'Next Round'}
                </>
              )}
            </button>

            {/* Auto Run Button */}
            {onAutoRun && (
              <button
                onClick={() => onAutoRun(3)}
                disabled={!canAutoRun}
                className={cn(
                  'flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-colors',
                  canAutoRun
                    ? 'bg-emerald-500 text-white hover:bg-emerald-600'
                    : 'bg-gray-700 text-gray-500 cursor-not-allowed'
                )}
                title="Automatically run 3 rounds and finish the debate"
              >
                {isRunningRound ? (
                  <>
                    <span className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
                    Auto Running...
                  </>
                ) : (
                  <>
                    <Zap size={18} />
                    Auto Run
                  </>
                )}
              </button>
            )}

            <button
              onClick={onEndDebate}
              disabled={!canEnd}
              className={cn(
                'flex items-center gap-2 px-4 py-2 rounded-lg font-medium transition-colors',
                canEnd
                  ? 'bg-red-500/20 text-red-400 hover:bg-red-500/30'
                  : 'bg-gray-700 text-gray-500 cursor-not-allowed'
              )}
            >
              {isEnding ? (
                <>
                  <span className="w-4 h-4 border-2 border-red-400/30 border-t-red-400 rounded-full animate-spin" />
                  Generating Report...
                </>
              ) : (
                <>
                  <Square size={18} />
                  Finish & Rank
                </>
              )}
            </button>
          </div>
        </div>

        {/* Right: View toggles and export */}
        <div className="flex items-center gap-4">
          {/* View Toggles */}
          <div className="flex items-center gap-2 bg-gray-800 rounded-lg p-1">
            <button
              onClick={toggleThinkingLog}
              className={cn(
                'flex items-center gap-1 px-3 py-1.5 rounded text-sm transition-colors',
                showThinkingLog
                  ? 'bg-gray-700 text-white'
                  : 'text-gray-400 hover:text-white'
              )}
            >
              {showThinkingLog ? <Eye size={14} /> : <EyeOff size={14} />}
              Thoughts
            </button>
            <button
              onClick={toggleToolCalls}
              className={cn(
                'flex items-center gap-1 px-3 py-1.5 rounded text-sm transition-colors',
                showToolCalls
                  ? 'bg-gray-700 text-white'
                  : 'text-gray-400 hover:text-white'
              )}
            >
              {showToolCalls ? <Eye size={14} /> : <EyeOff size={14} />}
              Tools
            </button>
          </div>

          {/* Export Buttons — only active after research completes */}
          <div className="flex items-center gap-2">
            {onExportPdf && (
              <button
                onClick={canExport ? onExportPdf : undefined}
                disabled={!canExport}
                className={cn(
                  'flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-colors border',
                  canExport
                    ? 'bg-blue-500/10 border-blue-500/20 text-blue-400 hover:bg-blue-500/20 cursor-pointer'
                    : 'bg-gray-800/50 border-gray-700/30 text-gray-600 cursor-not-allowed'
                )}
                title={canExport ? 'Export full research report as PDF' : 'Available after research completes'}
              >
                <FileText size={14} />
                PDF Report
              </button>
            )}
            <button
              onClick={canExport ? onExportMarkdown : undefined}
              disabled={!canExport}
              className={cn(
                'flex items-center gap-1 px-3 py-2 rounded-lg transition-colors text-sm',
                canExport
                  ? 'bg-gray-800 text-gray-300 hover:bg-gray-700 cursor-pointer'
                  : 'bg-gray-800/50 text-gray-600 cursor-not-allowed'
              )}
              title={canExport ? 'Export as Markdown' : 'Available after research completes'}
            >
              <Download size={14} />
              MD
            </button>
            <button
              onClick={canExport ? onExportJson : undefined}
              disabled={!canExport}
              className={cn(
                'flex items-center gap-1 px-3 py-2 rounded-lg transition-colors text-sm',
                canExport
                  ? 'bg-gray-800 text-gray-300 hover:bg-gray-700 cursor-pointer'
                  : 'bg-gray-800/50 text-gray-600 cursor-not-allowed'
              )}
              title={canExport ? 'Export raw JSON data' : 'Available after research completes'}
            >
              <Download size={14} />
              JSON
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
