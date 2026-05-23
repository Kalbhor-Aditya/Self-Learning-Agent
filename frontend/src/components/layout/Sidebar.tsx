import { MessageSquare, Zap, Server, Terminal, BookOpen, Wifi, WifiOff } from 'lucide-react';
import { useAgentStore } from '../../stores/agentStore';

interface Props {
  page: string;
  onNav: (p: string) => void;
}

const NAV = [
  { id: 'chat', label: 'Chat', icon: MessageSquare },
  { id: 'skills', label: 'Skills', icon: Zap },
  { id: 'mcp', label: 'MCP Servers', icon: Server },
  { id: 'logs', label: 'Live Logs', icon: Terminal },
  { id: 'audit', label: 'Audit Trail', icon: BookOpen },
];

export function Sidebar({ page, onNav }: Props) {
  const { connected, pendingSkillProposals } = useAgentStore();

  return (
    <aside className="w-56 bg-[#161b27] border-r border-slate-700/50 flex flex-col h-screen">
      {/* Logo */}
      <div className="p-4 border-b border-slate-700/50">
        <div className="flex items-center gap-2">
          <div className="w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center text-white font-bold text-sm">A</div>
          <div>
            <div className="text-white font-semibold text-sm">AgentOS</div>
            <div className="text-slate-500 text-xs">Autonomous Agent</div>
          </div>
        </div>
      </div>

      {/* Nav */}
      <nav className="flex-1 p-3 space-y-1">
        {NAV.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => onNav(id)}
            className={`nav-item w-full text-left ${page === id ? 'nav-item-active' : ''}`}
          >
            <Icon size={16} />
            <span className="flex-1">{label}</span>
            {id === 'skills' && pendingSkillProposals.length > 0 && (
              <span className="bg-yellow-500/20 text-yellow-400 text-xs px-1.5 py-0.5 rounded-full border border-yellow-500/30">
                {pendingSkillProposals.length}
              </span>
            )}
          </button>
        ))}
      </nav>

      {/* Connection status */}
      <div className="p-3 border-t border-slate-700/50">
        <div className={`flex items-center gap-2 text-xs ${connected ? 'text-green-400' : 'text-slate-500'}`}>
          {connected ? <Wifi size={14} /> : <WifiOff size={14} />}
          <span>{connected ? 'Connected' : 'Connecting...'}</span>
        </div>
      </div>
    </aside>
  );
}
