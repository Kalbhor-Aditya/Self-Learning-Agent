interface Props {
  confidence: number;
  successRate: number;
  usageCount: number;
}

export function SkillDNABadge({ confidence, successRate, usageCount }: Props) {
  const confColor = confidence > 0.7 ? 'text-green-400' : confidence > 0.4 ? 'text-yellow-400' : 'text-red-400';
  const pct = Math.round(confidence * 100);

  return (
    <div className="flex items-center gap-3 text-xs">
      <div className="flex items-center gap-1">
        <div className="w-8 h-1.5 bg-slate-700 rounded-full overflow-hidden">
          <div className={`h-full rounded-full ${pct > 70 ? 'bg-green-500' : pct > 40 ? 'bg-yellow-500' : 'bg-red-500'}`} style={{ width: `${pct}%` }} />
        </div>
        <span className={confColor}>{pct}%</span>
      </div>
      <span className="text-slate-500">✓ {Math.round(successRate * 100)}%</span>
      <span className="text-slate-500">{usageCount} uses</span>
    </div>
  );
}
