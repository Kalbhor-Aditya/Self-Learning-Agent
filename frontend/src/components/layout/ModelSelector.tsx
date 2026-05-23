import { useEffect, useState } from 'react';
import { ChevronDown, Lightbulb, X } from 'lucide-react';
import { useAgentStore } from '../../stores/agentStore';
import { api } from '../../lib/api';

interface ModelInfo {
  key: string;
  display_name: string;
  license: string;
  strengths: string[];
}

export function ModelSelector() {
  const { model, setModel, personality, setPersonality, autonomyLevel, setAutonomyLevel, modelSuggestion, setModelSuggestion } = useAgentStore();
  const [models, setModels] = useState<ModelInfo[]>([]);

  useEffect(() => {
    api.models().then(setModels).catch(() => {});
  }, []);

  const PERSONALITIES = [
    { id: 'focused', label: 'Focused', color: 'text-blue-400' },
    { id: 'creative', label: 'Creative', color: 'text-purple-400' },
    { id: 'analytical', label: 'Analytical', color: 'text-green-400' },
  ];

  return (
    <div className="flex items-center gap-4 flex-wrap">
      {/* Model dropdown */}
      <div className="relative">
        <select
          value={model}
          onChange={(e) => setModel(e.target.value)}
          className="input pr-8 appearance-none cursor-pointer text-xs min-w-[180px]"
        >
          {models.map((m) => (
            <option key={m.key} value={m.key}>{m.display_name} ({m.license})</option>
          ))}
          {models.length === 0 && (
            <option value={model}>{model}</option>
          )}
        </select>
        <ChevronDown size={14} className="absolute right-2 top-1/2 -translate-y-1/2 text-slate-500 pointer-events-none" />
      </div>

      {/* Personality */}
      <div className="flex items-center gap-1 bg-[#1c2333] border border-slate-700/50 rounded-lg p-1">
        {PERSONALITIES.map((p) => (
          <button
            key={p.id}
            onClick={() => setPersonality(p.id)}
            className={`px-3 py-1 rounded-md text-xs font-medium transition-colors ${
              personality === p.id
                ? `bg-slate-700 ${p.color}`
                : 'text-slate-500 hover:text-slate-300'
            }`}
          >
            {p.label}
          </button>
        ))}
      </div>

      {/* Autonomy slider */}
      <div className="flex items-center gap-2 text-xs text-slate-400">
        <span>Autonomy</span>
        <input
          type="range"
          min={0}
          max={100}
          step={10}
          value={autonomyLevel}
          onChange={(e) => setAutonomyLevel(Number(e.target.value))}
          className="w-20 accent-blue-500"
        />
        <span className="text-slate-300 w-8">{autonomyLevel}%</span>
      </div>

      {/* Model suggestion banner */}
      {modelSuggestion && (
        <div className="flex items-center gap-2 bg-yellow-500/10 border border-yellow-500/30 rounded-lg px-3 py-1.5 text-xs">
          <Lightbulb size={12} className="text-yellow-400 shrink-0" />
          <span className="text-yellow-200">Switch to <strong>{modelSuggestion.model}</strong>? {modelSuggestion.reason}</span>
          <button
            onClick={() => { setModel(modelSuggestion.model); setModelSuggestion(null); }}
            className="text-yellow-400 hover:text-yellow-300 underline ml-1"
          >
            Switch
          </button>
          <button onClick={() => setModelSuggestion(null)} className="text-slate-500 hover:text-slate-400 ml-1">
            <X size={12} />
          </button>
        </div>
      )}
    </div>
  );
}
