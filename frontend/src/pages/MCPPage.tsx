import { useEffect, useState } from 'react';
import { Server, CheckCircle, XCircle, AlertCircle, RefreshCw } from 'lucide-react';
import { MCPServer, api } from '../lib/api';

export function MCPPage() {
  const [servers, setServers] = useState<MCPServer[]>([]);
  const [loading, setLoading] = useState<Record<string, boolean>>({});

  const load = async () => {
    try {
      const s = await api.mcp.list();
      setServers(s);
    } catch { /* backend may not be up yet */ }
  };

  useEffect(() => { load(); }, []);

  const toggle = async (name: string, enabled: boolean) => {
    setLoading((p) => ({ ...p, [name]: true }));
    try {
      await api.mcp.toggle(name, enabled);
      await load();
    } finally {
      setLoading((p) => ({ ...p, [name]: false }));
    }
  };

  const healthIcon = (status: string) => {
    if (status === 'healthy') return <CheckCircle size={14} className="text-green-400" />;
    if (status === 'error') return <XCircle size={14} className="text-red-400" />;
    return <AlertCircle size={14} className="text-slate-500" />;
  };

  return (
    <div className="flex-1 flex flex-col h-full overflow-hidden">
      <div className="p-4 border-b border-slate-700/50 flex items-center justify-between">
        <div>
          <h1 className="text-lg font-semibold text-white">MCP Servers</h1>
          <p className="text-xs text-slate-400 mt-0.5">Toggle external tool servers on/off. All use Python (uvx).</p>
        </div>
        <button onClick={load} className="btn-ghost flex items-center gap-1 text-xs">
          <RefreshCw size={12} />
          Refresh
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-4 space-y-3">
        {servers.length === 0 && (
          <div className="text-center py-12 text-slate-500">
            <Server size={32} className="mx-auto mb-3 opacity-30" />
            <p>Connect to backend to see MCP servers.</p>
          </div>
        )}
        {servers.map((server) => (
          <div key={server.id} className={`card transition-all ${server.is_enabled ? 'border-blue-500/30 bg-blue-500/5' : ''}`}>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className={`w-10 h-10 rounded-xl flex items-center justify-center ${server.is_enabled ? 'bg-blue-500/20' : 'bg-slate-700/50'}`}>
                  <Server size={18} className={server.is_enabled ? 'text-blue-400' : 'text-slate-500'} />
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-white font-medium text-sm">{server.display_name}</span>
                    <div className="flex items-center gap-1 text-xs">
                      {healthIcon(server.health_status)}
                      <span className={
                        server.health_status === 'healthy' ? 'text-green-400' :
                        server.health_status === 'error' ? 'text-red-400' : 'text-slate-500'
                      }>{server.health_status}</span>
                    </div>
                  </div>
                  <div className="flex flex-wrap gap-1 mt-1">
                    {server.capabilities?.map((cap) => (
                      <span key={cap} className="text-xs bg-slate-800 text-slate-500 px-1.5 py-0.5 rounded">{cap}</span>
                    ))}
                  </div>
                  {server.error_message && (
                    <div className="text-xs text-red-400 mt-1">{server.error_message}</div>
                  )}
                </div>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={server.is_enabled}
                  onChange={(e) => toggle(server.name, e.target.checked)}
                  disabled={loading[server.name]}
                  className="sr-only peer"
                />
                <div className="w-11 h-6 bg-slate-700 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-blue-600"></div>
              </label>
            </div>
          </div>
        ))}

        <div className="card border-dashed border-slate-600 text-center py-6">
          <p className="text-xs text-slate-500">
            MCP servers require <code className="text-slate-400">uvx</code> (Python). Install: <code className="text-slate-400">pip install uv</code>
          </p>
        </div>
      </div>
    </div>
  );
}
