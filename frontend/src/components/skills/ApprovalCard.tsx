import { useState } from 'react';
import { Check, X, ChevronDown, ChevronUp, Cpu } from 'lucide-react';
import { Skill, api } from '../../lib/api';

interface Props {
  skill: Skill;
  onDecision: () => void;
}

export function ApprovalCard({ skill, onDecision }: Props) {
  const [codeExpanded, setCodeExpanded] = useState(false);
  const [loading, setLoading] = useState<'approving' | 'rejecting' | null>(null);

  const approve = async () => {
    setLoading('approving');
    await api.skills.approve(skill.id);
    onDecision();
  };

  const reject = async () => {
    setLoading('rejecting');
    await api.skills.reject(skill.id);
    onDecision();
  };

  const sandboxOk = !skill.sandbox_error;

  return (
    <div className="card border-yellow-500/30 bg-yellow-500/5 animate-fade-in">
      {/* Header */}
      <div className="flex items-start justify-between gap-3 mb-3">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-yellow-500/20 rounded-lg flex items-center justify-center">
            <Cpu size={16} className="text-yellow-400" />
          </div>
          <div>
            <div className="text-white font-semibold text-sm">{skill.name}</div>
            <div className="text-slate-400 text-xs">{skill.description}</div>
          </div>
        </div>
        <div className={`text-xs px-2 py-0.5 rounded-full border ${sandboxOk ? 'bg-green-500/10 border-green-500/30 text-green-400' : 'bg-red-500/10 border-red-500/30 text-red-400'}`}>
          {sandboxOk ? '✓ Sandbox passed' : '✗ Sandbox failed'}
        </div>
      </div>

      {/* Tags */}
      <div className="flex flex-wrap gap-1.5 mb-3">
        {skill.tags?.map((t) => (
          <span key={t} className="text-xs bg-slate-700/50 text-slate-400 px-2 py-0.5 rounded-full">{t}</span>
        ))}
        {skill.proposed_by_model && (
          <span className="text-xs bg-blue-500/10 text-blue-400 border border-blue-500/20 px-2 py-0.5 rounded-full">
            by {skill.proposed_by_model}
          </span>
        )}
      </div>

      {/* Sandbox output */}
      {skill.sandbox_output && (
        <div className="mb-3 bg-slate-900/50 rounded-lg p-2 text-xs font-mono text-slate-400 border border-slate-700/30">
          <div className="text-slate-600 mb-1">Sandbox output ({skill.sandbox_duration_ms}ms):</div>
          <div className="text-green-300">{skill.sandbox_output.slice(0, 300)}</div>
        </div>
      )}
      {skill.sandbox_error && (
        <div className="mb-3 bg-red-900/20 rounded-lg p-2 text-xs font-mono text-red-400 border border-red-700/30">
          Error: {skill.sandbox_error}
        </div>
      )}

      {/* Code toggle */}
      <button
        onClick={() => setCodeExpanded(!codeExpanded)}
        className="flex items-center gap-1 text-xs text-slate-500 hover:text-slate-300 transition-colors mb-2"
      >
        {codeExpanded ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
        {codeExpanded ? 'Hide code' : 'View code'}
      </button>

      {codeExpanded && (
        <pre className="bg-slate-900 border border-slate-700 rounded-lg p-3 text-xs font-mono text-slate-300 overflow-x-auto max-h-60 mb-3">
          <code>{skill.code}</code>
        </pre>
      )}

      {/* Actions */}
      <div className="flex items-center gap-2 pt-2 border-t border-slate-700/30">
        <button
          onClick={approve}
          disabled={!!loading}
          className="btn-success flex items-center gap-1"
        >
          <Check size={14} />
          {loading === 'approving' ? 'Approving...' : 'Approve'}
        </button>
        <button
          onClick={reject}
          disabled={!!loading}
          className="btn-danger flex items-center gap-1"
        >
          <X size={14} />
          {loading === 'rejecting' ? 'Rejecting...' : 'Reject'}
        </button>
      </div>
    </div>
  );
}
