import { useEffect, useRef, useState } from 'react';
import { Terminal, Pause, Play, Trash2 } from 'lucide-react';
import { LogEntry, api } from '../lib/api';

const LEVEL_COLORS: Record<string, string> = {
  DEBUG: 'text-slate-600',
  INFO: 'text-slate-300',
  WARNING: 'text-yellow-400',
  ERROR: 'text-red-400',
  CRITICAL: 'text-red-300 font-bold',
};

const LOGGER_COLORS: Record<string, string> = {
  agent: 'text-blue-400',
  llm: 'text-purple-400',
  skill: 'text-green-400',
  mcp: 'text-orange-400',
  api: 'text-cyan-400',
  memory: 'text-pink-400',
};

export function LogsPage() {
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [paused, setPaused] = useState(false);
  const [filter, setFilter] = useState('');
  const [levelFilter, setLevelFilter] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);
  const esRef = useRef<EventSource | null>(null);

  useEffect(() => {
    // Load snapshot first
    api.logs.snapshot().then(({ logs: snap }) => setLogs(snap));

    // Stream live logs
    const es = new EventSource('http://localhost:8000/api/logs/stream');
    esRef.current = es;
    es.onmessage = (e) => {
      if (paused) return;
      try {
        const entry = JSON.parse(e.data);
        if (entry.type === 'ping') return;
        setLogs((prev) => [...prev.slice(-500), entry]);
      } catch { /* ignore */ }
    };
    return () => es.close();
  }, []);

  useEffect(() => {
    if (!paused) bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [logs, paused]);

  const filtered = logs.filter((l) => {
    if (levelFilter && l.level !== levelFilter) return false;
    if (filter && !l.msg.toLowerCase().includes(filter.toLowerCase()) && !l.logger.includes(filter)) return false;
    return true;
  });

  return (
    <div className="flex flex-col h-full">
      <div className="p-4 border-b border-slate-700/50 flex items-center gap-3 flex-wrap">
        <div className="flex items-center gap-2">
          <Terminal size={16} className="text-green-400" />
          <h1 className="text-lg font-semibold text-white">Live Logs</h1>
          <span className="text-xs text-slate-500">{filtered.length} entries</span>
        </div>
        <input
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          placeholder="Filter logs..."
          className="input text-xs max-w-xs"
        />
        <select
          value={levelFilter}
          onChange={(e) => setLevelFilter(e.target.value)}
          className="input text-xs w-auto"
        >
          <option value="">All levels</option>
          {['DEBUG', 'INFO', 'WARNING', 'ERROR'].map((l) => (
            <option key={l} value={l}>{l}</option>
          ))}
        </select>
        <button onClick={() => setPaused(!paused)} className="btn-ghost flex items-center gap-1 text-xs">
          {paused ? <Play size={12} /> : <Pause size={12} />}
          {paused ? 'Resume' : 'Pause'}
        </button>
        <button onClick={() => setLogs([])} className="btn-ghost flex items-center gap-1 text-xs">
          <Trash2 size={12} /> Clear
        </button>
      </div>

      <div className="flex-1 overflow-y-auto bg-slate-950 p-3 font-mono text-xs">
        {filtered.map((log, i) => (
          <div key={i} className="flex gap-2 leading-5 hover:bg-slate-900/30 px-1 rounded">
            <span className="text-slate-700 shrink-0">{log.ts?.slice(11, 19)}</span>
            <span className={`shrink-0 w-16 ${LOGGER_COLORS[log.logger] || 'text-slate-400'}`}>{log.logger}</span>
            <span className={`shrink-0 w-14 ${LEVEL_COLORS[log.level] || 'text-slate-400'}`}>{log.level}</span>
            <span className={LEVEL_COLORS[log.level] || 'text-slate-400'}>{log.msg}</span>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
