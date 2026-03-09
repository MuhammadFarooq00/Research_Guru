import { Search, Wifi, WifiOff, Brain } from 'lucide-react';
import { cn } from '@/lib/utils';

interface HeaderProps {
  isConnected?: boolean;
  debateTopic?: string;
}

export function Header({ isConnected, debateTopic }: HeaderProps) {
  return (
    <header className="bg-gray-900 border-b border-gray-800 px-6 py-4">
      <div className="flex items-center justify-between">
        {/* Logo and Title */}
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500 to-cyan-400 flex items-center justify-center shadow-lg shadow-blue-500/20">
            <Search size={22} className="text-white" />
          </div>
          <div>
            <h1 className="text-xl font-bold text-white tracking-tight">
              Research<span className="text-blue-400">IQ</span>
            </h1>
            <p className="text-xs text-gray-500">Multi-Agent Research Intelligence</p>
          </div>
        </div>

        {/* Current Research Question (if active) */}
        {debateTopic && (
          <div className="flex-1 text-center px-8">
            <p className="text-gray-500 text-xs uppercase tracking-wider mb-0.5">Research Question</p>
            <p className="text-white font-medium truncate max-w-xl mx-auto text-sm">
              {debateTopic}
            </p>
          </div>
        )}

        {/* Right side */}
        <div className="flex items-center gap-4">
          {/* Powered by badge */}
          <div className="hidden md:flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-gray-800 text-gray-400 text-xs">
            <Brain size={12} className="text-blue-400" />
            Powered by AI Agents
          </div>

          {/* Connection Status */}
          {isConnected !== undefined && (
            <div
              className={cn(
                'flex items-center gap-2 px-3 py-1.5 rounded-full text-sm',
                isConnected
                  ? 'bg-green-500/20 text-green-400'
                  : 'bg-red-500/20 text-red-400'
              )}
            >
              {isConnected ? (
                <>
                  <Wifi size={14} />
                  Live
                </>
              ) : (
                <>
                  <WifiOff size={14} />
                  Offline
                </>
              )}
            </div>
          )}
        </div>
      </div>
    </header>
  );
}
