import { useEffect, useState } from 'react';
import { RefreshCw, Zap, Clock, ShieldCheck, Bot, ChevronDown, ChevronRight, X } from 'lucide-react';
import { Skill, BuiltinSkill, api } from '../lib/api';
import { ApprovalCard } from '../components/skills/ApprovalCard';
import { SkillDNABadge } from '../components/skills/SkillDNABadge';

// Icon color per skill category
const BUILTIN_COLORS: Record<string, string> = {
  web_search:      'text-blue-400 bg-blue-500/15 border-blue-500/25',
  file_ops:        'text-emerald-400 bg-emerald-500/15 border-emerald-500/25',
  code_execution:  'text-purple-400 bg-purple-500/15 border-purple-500/25',
  http_request:    'text-cyan-400 bg-cyan-500/15 border-cyan-500/25',
  text_processing: 'text-amber-400 bg-amber-500/15 border-amber-500/25',
  memory_ops:      'text-rose-400 bg-rose-500/15 border-rose-500/25',
};

function BuiltinSkillCard({ skill }: { skill: BuiltinSkill }) {
  const [open, setOpen] = useState(false);
  const color = BUILTIN_COLORS[skill.name] ?? 'text-slate-400 bg-slate-500/15 border-slate-500/25';

  return (
    <div className="card hover:border-slate-600 transition-colors">
      <div className="flex items-start gap-3">
        <div className={`w-8 h-8 rounded-lg flex items-center justify-center border ${color} shrink-0`}>
          <Zap size={14} />
        </div>
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap">
            <span className="text-white font-medium text-sm">{skill.name}</span>
            <span className="text-[10px] bg-green-500/15 text-green-400 border border-green-500/25 px-1.5 py-0.5 rounded-full flex items-center gap-1">
              <ShieldCheck size={9} /> built-in
            </span>
          </div>
          <p className="text-xs text-slate-400 mt-0.5 leading-relaxed">{skill.description}</p>

          {/* Args toggle */}
          <button
            onClick={() => setOpen(v => !v)}
            className="flex items-center gap-1 text-[10px] text-slate-600 hover:text-slate-400 mt-1.5 transition-colors"
          >
            {open ? <ChevronDown size={10} /> : <ChevronRight size={10} />}
            parameters
          </button>
          {open && (
            <div className="mt-1 bg-slate-900/60 rounded px-2 py-1.5 text-[10px] font-mono text-slate-400 border border-slate-700/40">
              {skill.args}
            </div>
          )}
        </div>
        <div className="flex flex-wrap gap-1 shrink-0">
          {skill.tags.map(t => (
            <span key={t} className="text-[10px] bg-slate-800 text-slate-500 px-1.5 py-0.5 rounded-full">{t}</span>
          ))}
        </div>
      </div>
    </div>
  );
}

function AgentSkillCard({ skill }: { skill: Skill }) {
  return (
    <div className="card hover:border-slate-600 transition-colors">
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 bg-violet-500/20 rounded-lg flex items-center justify-center border border-violet-500/25 shrink-0">
            <Bot size={14} className="text-violet-400" />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <span className="text-white font-medium text-sm">{skill.name}</span>
              <span className="text-xs text-slate-600">v{skill.version}</span>
              <span className="text-[10px] bg-violet-500/15 text-violet-400 border border-violet-500/25 px-1.5 py-0.5 rounded-full flex items-center gap-1">
                <Bot size={9} /> ai-generated
              </span>
              {skill.is_composite && (
                <span className="text-[10px] bg-purple-500/15 text-purple-400 px-1.5 py-0.5 rounded-full border border-purple-500/20">composite</span>
              )}
            </div>
            <p className="text-xs text-slate-400 mt-0.5">{skill.description}</p>
          </div>
        </div>
        <SkillDNABadge
          confidence={skill.confidence_score}
          successRate={skill.success_rate}
          usageCount={skill.usage_count}
        />
      </div>
      <div className="flex flex-wrap gap-1.5 mt-2">
        {skill.tags?.map(t => (
          <span key={t} className="text-xs bg-slate-800 text-slate-500 px-2 py-0.5 rounded-full">{t}</span>
        ))}
        {skill.proposed_by_model && (
          <span className="text-xs bg-blue-500/10 text-blue-400 border border-blue-500/20 px-2 py-0.5 rounded-full">
            by {skill.proposed_by_model}
          </span>
        )}
      </div>
    </div>
  );
}

export function SkillsPage() {
  const [builtins, setBuiltins] = useState<BuiltinSkill[]>([]);
  const [approved, setApproved] = useState<Skill[]>([]);
  const [pending, setPending] = useState<Skill[]>([]);
  const [tab, setTab] = useState<'builtin' | 'ai-active' | 'pending'>('builtin');
  const [loading, setLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const [b, a, p] = await Promise.all([
        api.skills.builtins(),
        api.skills.list(),
        api.skills.pending(),
      ]);
      setBuiltins(b);
      setApproved(a);
      setPending(p);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  // Poll for new proposals every 4 s
  useEffect(() => {
    const interval = setInterval(async () => {
      const { has_item } = await api.skills.pollQueue();
      if (has_item) load();
    }, 4000);
    return () => clearInterval(interval);
  }, []);

  const tabCls = (active: boolean, accent = 'blue') => {
    const on: Record<string, string> = {
      blue:   'bg-blue-600/20 text-blue-400 border border-blue-500/30',
      violet: 'bg-violet-600/20 text-violet-400 border border-violet-500/30',
      yellow: 'bg-yellow-600/20 text-yellow-400 border border-yellow-500/30',
    };
    return `px-3 py-1.5 text-xs rounded-lg transition-colors flex items-center gap-1 ${
      active ? on[accent] : 'text-slate-400 hover:text-slate-200'
    }`;
  };

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden">
      {/* Header */}
      <div className="p-4 border-b border-slate-700/50 flex items-center justify-between">
        <div className="flex items-center gap-3 flex-wrap">
          <h1 className="text-lg font-semibold text-white">Skill Repository</h1>
          <div className="flex gap-1">
            {/* Tab 1 — Pre-built */}
            <button onClick={() => setTab('builtin')} className={tabCls(tab === 'builtin', 'blue')}>
              <ShieldCheck size={11} />
              Pre-built ({builtins.length})
            </button>

            {/* Tab 2 — AI-generated active */}
            <button onClick={() => setTab('ai-active')} className={tabCls(tab === 'ai-active', 'violet')}>
              <Bot size={11} />
              AI Skills ({approved.length})
            </button>

            {/* Tab 3 — Awaiting approval */}
            <button onClick={() => setTab('pending')} className={tabCls(tab === 'pending', 'yellow')}>
              {pending.length > 0 && (
                <span className="w-1.5 h-1.5 rounded-full bg-yellow-400 animate-pulse-dot" />
              )}
              <Clock size={11} />
              Pending ({pending.length})
            </button>
          </div>
        </div>

        <button onClick={load} disabled={loading} className="btn-ghost flex items-center gap-1 text-xs">
          <RefreshCw size={12} className={loading ? 'animate-spin' : ''} />
          Refresh
        </button>
      </div>

      {/* Body */}
      <div className="flex-1 overflow-y-auto p-4">

        {/* ── Pre-built skills ────────────────────────────────────── */}
        {tab === 'builtin' && (
          <div className="space-y-3">
            <p className="text-xs text-slate-500 mb-3">
              These skills ship with the system and are always active. They cannot be removed or modified.
            </p>
            {builtins.length === 0 ? (
              <div className="text-center py-12 text-slate-500">
                <ShieldCheck size={32} className="mx-auto mb-3 opacity-30" />
                <p>Loading built-in skills...</p>
              </div>
            ) : (
              builtins.map(s => <BuiltinSkillCard key={s.name} skill={s} />)
            )}
          </div>
        )}

        {/* ── AI-generated active skills ───────────────────────────── */}
        {tab === 'ai-active' && (
          <div className="space-y-3">
            <p className="text-xs text-slate-500 mb-3">
              Skills auto-generated by the agent and approved by you. They run alongside pre-built skills.
            </p>
            {approved.length === 0 ? (
              <div className="text-center py-12 text-slate-500">
                <Bot size={32} className="mx-auto mb-3 opacity-30" />
                <p className="text-sm">No AI skills approved yet.</p>
                <p className="text-xs mt-1">The agent proposes new skills when it detects capability gaps.</p>
              </div>
            ) : (
              approved.map(s => <AgentSkillCard key={s.id} skill={s} />)
            )}
          </div>
        )}

        {/* ── Pending approval ─────────────────────────────────────── */}
        {tab === 'pending' && (
          <div className="space-y-4">
            {pending.length === 0 ? (
              <div className="text-center py-12 text-slate-500">
                <Clock size={32} className="mx-auto mb-3 opacity-30" />
                <p className="text-sm">No skills awaiting approval.</p>
                <p className="text-xs mt-1">Skills appear here when the agent detects capability gaps.</p>
              </div>
            ) : (
              <>
                <p className="text-xs text-slate-400">
                  Review these auto-generated skills. Approve to add to the AI Skills pool, or reject to discard.
                </p>
                {pending.map(s => (
                  <ApprovalCard key={s.id} skill={s} onDecision={load} />
                ))}
              </>
            )}
          </div>
        )}

      </div>
    </div>
  );
}
