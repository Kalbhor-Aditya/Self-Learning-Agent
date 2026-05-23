import { useEffect, useState } from 'react';
import { BookOpen } from 'lucide-react';
import { AuditEntry, TaskSummary, api } from '../lib/api';

export function AuditPage() {
  const [tasks, setTasks] = useState<TaskSummary[]>([]);
  const [selectedTask, setSelectedTask] = useState<string | null>(null);
  const [entries, setEntries] = useState<AuditEntry[]>([]);

  useEffect(() => {
    api.audit.tasks().then(setTasks).catch(() => {});
  }, []);

  const selectTask = async (id: string) => {
    setSelectedTask(id);
    const e = await api.audit.entries(id);
    setEntries(e);
  };

  const statusColor: Record<string, string> = {
    completed: 'text-green-400',
    failed: 'text-red-400',
    planning: 'text-yellow-400',
    executing: 'text-blue-400',
  };

  const eventColors: Record<string, string> = {
    decision: 'bg-blue-500/10 text-blue-400 border-blue-500/30',
    skill_call: 'bg-green-500/10 text-green-400 border-green-500/30',
    mcp_call: 'bg-orange-500/10 text-orange-400 border-orange-500/30',
    model_switch: 'bg-purple-500/10 text-purple-400 border-purple-500/30',
    reflection: 'bg-pink-500/10 text-pink-400 border-pink-500/30',
  };

  return (
    <div className="flex h-full overflow-hidden">
      {/* Task list */}
      <div className="w-72 border-r border-slate-700/50 flex flex-col">
        <div className="p-4 border-b border-slate-700/50">
          <h1 className="text-lg font-semibold text-white flex items-center gap-2">
            <BookOpen size={18} />
            Audit Trail
          </h1>
        </div>
        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {tasks.length === 0 && (
            <p className="text-xs text-slate-500 p-3">No tasks yet. Run a task in Chat.</p>
          )}
          {tasks.map((t) => (
            <button
              key={t.id}
              onClick={() => selectTask(t.id)}
              className={`w-full text-left p-3 rounded-lg transition-colors ${selectedTask === t.id ? 'bg-blue-600/20 border border-blue-500/30' : 'hover:bg-slate-800/50'}`}
            >
              <div className="flex items-center justify-between mb-1">
                <span className={`text-xs font-medium ${statusColor[t.status] || 'text-slate-400'}`}>{t.status}</span>
                {t.duration_ms && <span className="text-xs text-slate-600">{(t.duration_ms / 1000).toFixed(1)}s</span>}
              </div>
              <div className="text-xs text-slate-300 line-clamp-2">{t.user_message}</div>
              <div className="flex items-center gap-2 mt-1 text-xs text-slate-600">
                <span>{t.model_used || 'unknown'}</span>
                <span>•</span>
                <span>{t.personality_mode || 'focused'}</span>
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Audit entries */}
      <div className="flex-1 overflow-y-auto p-4">
        {!selectedTask ? (
          <div className="flex items-center justify-center h-full text-slate-500 text-sm">
            Select a task to view its audit trail
          </div>
        ) : entries.length === 0 ? (
          <div className="flex items-center justify-center h-full text-slate-500 text-sm">
            No audit entries for this task
          </div>
        ) : (
          <div className="relative">
            {/* Timeline line */}
            <div className="absolute left-4 top-0 bottom-0 w-px bg-slate-700/50" />
            <div className="space-y-4 ml-10">
              {entries.map((entry) => (
                <div key={entry.id} className="relative animate-fade-in">
                  {/* Dot */}
                  <div className={`absolute -left-10 w-3 h-3 rounded-full border-2 border-slate-900 top-1 ${
                    entry.event_type === 'decision' ? 'bg-blue-500' :
                    entry.event_type === 'skill_call' ? 'bg-green-500' :
                    entry.event_type === 'reflection' ? 'bg-pink-500' : 'bg-slate-500'
                  }`} />
                  <div className="card">
                    <div className="flex items-center gap-2 mb-2">
                      <span className={`text-xs px-2 py-0.5 rounded-full border ${eventColors[entry.event_type] || 'bg-slate-500/10 text-slate-400 border-slate-500/30'}`}>
                        {entry.event_type}
                      </span>
                      <span className="text-xs text-slate-600">{new Date(entry.timestamp).toLocaleTimeString()}</span>
                      {entry.model_at_time && <span className="text-xs text-slate-600">• {entry.model_at_time}</span>}
                    </div>
                    {entry.reasoning && (
                      <p className="text-xs text-slate-300 mb-2">{entry.reasoning}</p>
                    )}
                    {entry.data && Object.keys(entry.data).length > 0 && (
                      <pre className="text-xs text-slate-500 bg-slate-900/50 rounded p-2 overflow-x-auto">
                        {JSON.stringify(entry.data, null, 2).slice(0, 300)}
                      </pre>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
