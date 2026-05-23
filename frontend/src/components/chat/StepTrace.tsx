import { useState } from 'react';
import { CheckCircle2, XCircle, ChevronDown, ChevronRight, Wrench, Server } from 'lucide-react';
import { ExecutedStep } from '../../stores/agentStore';

interface StepTraceProps {
  steps: ExecutedStep[];
  collapsed?: boolean;
}

export function StepTrace({ steps, collapsed = false }: StepTraceProps) {
  const [open, setOpen] = useState(!collapsed);

  if (steps.length === 0) return null;

  const successCount = steps.filter((s) => s.success).length;

  return (
    <div className="mt-2 mb-3 border border-slate-700/40 rounded-lg overflow-hidden text-xs">
      <button
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center gap-2 px-3 py-2 bg-slate-800/60 hover:bg-slate-800 transition-colors text-left"
      >
        {open ? <ChevronDown size={12} className="text-slate-500 shrink-0" /> : <ChevronRight size={12} className="text-slate-500 shrink-0" />}
        <span className="text-slate-400 font-medium">{steps.length} steps executed</span>
        <span className="ml-auto flex items-center gap-1">
          <CheckCircle2 size={11} className="text-green-400" />
          <span className="text-green-400">{successCount}</span>
          {steps.length - successCount > 0 && (
            <>
              <XCircle size={11} className="text-red-400 ml-1" />
              <span className="text-red-400">{steps.length - successCount}</span>
            </>
          )}
        </span>
      </button>

      {open && (
        <div className="divide-y divide-slate-700/30">
          {steps.map((step, i) => (
            <StepRow key={i} step={step} />
          ))}
        </div>
      )}
    </div>
  );
}

function StepRow({ step }: { step: ExecutedStep }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <div className={`px-3 py-2 ${step.success ? 'bg-slate-900/40' : 'bg-red-950/20'}`}>
      <div className="flex items-start gap-2 cursor-pointer" onClick={() => step.result && setExpanded((v) => !v)}>
        {step.success
          ? <CheckCircle2 size={13} className="text-green-400 shrink-0 mt-0.5" />
          : <XCircle size={13} className="text-red-400 shrink-0 mt-0.5" />}

        <span className="text-slate-300 flex-1 leading-relaxed">{step.description}</span>

        <div className="flex items-center gap-1.5 shrink-0 ml-2">
          {step.skill && step.skill !== 'MISSING' && (
            <span className="flex items-center gap-1 bg-blue-500/15 border border-blue-500/30 text-blue-300 rounded px-1.5 py-0.5">
              <Wrench size={9} />
              {step.skill}
            </span>
          )}
          {step.mcp_tool && (
            <span className="flex items-center gap-1 bg-purple-500/15 border border-purple-500/30 text-purple-300 rounded px-1.5 py-0.5">
              <Server size={9} />
              {step.mcp_tool}
            </span>
          )}
          {step.skill === 'MISSING' && (
            <span className="bg-yellow-500/15 border border-yellow-500/30 text-yellow-300 rounded px-1.5 py-0.5">
              skill missing
            </span>
          )}
        </div>
      </div>

      {expanded && step.result && (
        <div className="mt-1.5 ml-5 text-slate-400 bg-slate-800/50 rounded p-2 font-mono text-[10px] leading-relaxed whitespace-pre-wrap max-h-24 overflow-y-auto">
          {step.result}
        </div>
      )}
    </div>
  );
}
