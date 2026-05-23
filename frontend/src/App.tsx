import { useState } from 'react';
import { Sidebar } from './components/layout/Sidebar';
import { ModelSelector } from './components/layout/ModelSelector';
import { ChatPanel } from './components/chat/ChatPanel';
import { SkillsPage } from './pages/SkillsPage';
import { MCPPage } from './pages/MCPPage';
import { LogsPage } from './pages/LogsPage';
import { AuditPage } from './pages/AuditPage';
function App() {
  const [page, setPage] = useState('chat');

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar page={page} onNav={setPage} />
      <div className="flex-1 flex flex-col overflow-hidden">
        <header className="border-b border-slate-700/50 px-4 py-2.5 bg-[#161b27] flex items-center gap-4 flex-wrap">
          <ModelSelector />
        </header>
        <main className="flex-1 overflow-hidden">
          {page === 'chat' && <ChatPanel onNav={setPage} />}
          {page === 'skills' && <SkillsPage />}
          {page === 'mcp' && <MCPPage />}
          {page === 'logs' && <LogsPage />}
          {page === 'audit' && <AuditPage />}
        </main>
      </div>
    </div>
  );
}

export default App;
