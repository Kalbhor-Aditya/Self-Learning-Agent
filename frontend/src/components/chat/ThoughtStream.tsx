import { ChevronDown, ChevronUp, Brain } from 'lucide-react';
import { useState } from 'react';
import { useAgentStore } from '../../stores/agentStore';

export function ThoughtStream() {
  const { thoughts, isRunning } = useAgentStore();
  const [expanded, setExpanded] = useState(true);

  if (thoughts.length === 0) return null;

  return (
    <div className="mx-4 mb-2 bg-slate-900/50 border border-slate-700/30 rounded-lg overflow-hidden">
      <button
        onClick={() => setExpanded(!expanded)}
        className="w-full flex items-center justify-between px-3 py-2 text-xs text-slate-400 hover:text-slate-300 hover:bg-slate-800/30 transition-colors"
      >
        <div className="flex items-center gap-2">
          <Brain size={12} className={isRunning ? 'text-blue-400 animate-pulse-dot' : 'text-slate-500'} />
          <span>Agent thoughts ({thoughts.length})</span>
        </div>
        {expanded ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
      </button>
      {expanded && (
        <div className="px-3 pb-3 max-h-40 overflow-y-auto space-y-1">
          {thoughts.map((t, i) => (
            <div key={i} className="text-xs text-slate-500 font-mono flex gap-2 animate-fade-in">
              <span className="text-slate-700 shrink-0">{String(i + 1).padStart(2, '0')}</span>
              <span>{t}</span>
            </div>
          ))}
          {isRunning && (
            <div className="flex items-center gap-1 text-xs text-blue-500">
              <span className="animate-pulse-dot">●</span>
              <span>Thinking...</span>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
