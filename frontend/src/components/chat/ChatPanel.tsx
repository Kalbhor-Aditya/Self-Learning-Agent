import { useEffect, useRef } from 'react';
import { useState } from 'react';
import { Send, Square, Trash2, Sparkles } from 'lucide-react';
import { useAgentStore } from '../../stores/agentStore';
import { useWebSocket } from '../../hooks/useWebSocket';
import { MessageBubble } from './MessageBubble';
import { ThoughtStream } from './ThoughtStream';
import { StepTrace } from './StepTrace';
import { Bot, Brain, PlugZap } from 'lucide-react';

interface ChatPanelProps {
  onNav?: (page: string) => void;
}

export function ChatPanel({ onNav }: ChatPanelProps) {
  const { messages, streamingContent, currentSteps, isRunning, clearMessages, clearThoughts, addMessage, memoryInfo, suggestions, mcpSuggestions } = useAgentStore();
  const { sendMessage } = useWebSocket();
  const [input, setInput] = useState('');
  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);

  // Scroll to bottom only when a new finalized message is added, not on every streaming token
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages.length]);

  const handleSend = () => {
    const text = input.trim();
    if (!text || isRunning) return;
    addMessage({ role: 'user', content: text });
    clearThoughts();
    useAgentStore.getState().finalizeStream(undefined); // clear any leftover steps
    sendMessage(text);
    setInput('');
  };

  const handleKey = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-4 space-y-4">
        {messages.length === 0 && (
          <div className="flex flex-col items-center justify-center h-full text-center gap-4">
            <div className="w-16 h-16 bg-blue-600/20 rounded-full flex items-center justify-center">
              <Bot size={28} className="text-blue-400" />
            </div>
            <div>
              <h2 className="text-lg font-semibold text-white mb-1">Autonomous AI Agent</h2>
              <p className="text-slate-400 text-sm max-w-md">
                Tell me any task. I'll plan, execute with skills, and learn — auto-discovering new capabilities as needed.
              </p>
            </div>
            <div className="grid grid-cols-2 gap-2 max-w-lg w-full">
              {['Search the web for AI trends', 'Calculate compound interest for $1000 at 7% over 10 years', 'Write a Python function to parse JSON', 'What files are in my project?'].map((ex) => (
                <button
                  key={ex}
                  onClick={() => setInput(ex)}
                  className="text-left text-xs bg-[#1c2333] border border-slate-700/50 rounded-lg p-3 text-slate-400 hover:text-slate-200 hover:border-blue-500/50 transition-all"
                >
                  {ex}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <MessageBubble key={msg.id} message={msg} />
        ))}

        {/* Live step trace while running */}
        {(currentSteps.length > 0 || streamingContent) && (
          <div className="flex gap-3 animate-fade-in">
            <div className="w-8 h-8 rounded-full bg-slate-700 flex items-center justify-center shrink-0">
              <Bot size={14} />
            </div>
            <div className="max-w-[80%] bg-[#1c2333] border border-slate-700/50 rounded-2xl rounded-tl-sm px-4 py-3 flex-1">
              {/* Live steps inline */}
              {currentSteps.length > 0 && (
                <StepTrace steps={currentSteps} collapsed={false} />
              )}
              {streamingContent && (
                <>
                  {/* Plain text during streaming — no markdown re-parsing on every token */}
                  <div className="text-slate-200 text-sm leading-relaxed whitespace-pre-wrap">
                    {streamingContent}
                  </div>
                  <span className="inline-block w-1.5 h-4 bg-blue-400 ml-0.5 animate-pulse-dot" />
                </>
              )}
            </div>
          </div>
        )}

        {/* Proactive suggestions (shown after agent finishes, before input) */}
        {suggestions.length > 0 && !isRunning && (
          <div className="flex flex-col gap-2 px-1 animate-fade-in">
            <div className="flex items-center gap-1.5 text-xs text-slate-500">
              <Sparkles size={11} />
              <span>Suggested follow-ups</span>
            </div>
            <div className="flex flex-wrap gap-2">
              {suggestions.map((s, i) => (
                <button
                  key={i}
                  onClick={() => setInput(s)}
                  className="text-xs bg-[#1c2333] border border-slate-700/50 rounded-full px-3 py-1.5 text-slate-300 hover:text-white hover:border-blue-500/50 hover:bg-blue-600/10 transition-all"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        <div ref={bottomRef} />
      </div>

      {/* MCP disabled banners — shown when agent was blocked by a disabled MCP server */}
      {mcpSuggestions.length > 0 && (
        <div className="mx-4 mb-1 space-y-1">
          {mcpSuggestions.map((s) => (
            <div
              key={s.server_name}
              className="flex items-center gap-2 bg-orange-500/10 border border-orange-500/30 rounded-lg px-3 py-2 text-xs"
            >
              <PlugZap size={13} className="text-orange-400 shrink-0" />
              <span className="text-orange-200 flex-1">
                <span className="font-semibold">{s.display_name} MCP</span> is disabled — enable it to use this capability.
              </span>
              <button
                onClick={() => onNav?.('mcp')}
                className="text-orange-400 border border-orange-500/40 rounded px-2 py-0.5 hover:bg-orange-500/20 transition-colors whitespace-nowrap"
              >
                Enable in MCP Panel →
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Thought stream */}
      <ThoughtStream />

      {/* Input area */}
      <div className="p-4 border-t border-slate-700/50">
        <div className="flex gap-2 items-end">
          <button
            onClick={() => { clearMessages(); clearThoughts(); }}
            className="btn-ghost p-2 shrink-0"
            title="Clear chat"
          >
            <Trash2 size={16} />
          </button>
          <div className="flex-1 relative">
            <textarea
              ref={textareaRef}
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKey}
              placeholder="Describe a task... (Enter to send, Shift+Enter for newline)"
              disabled={isRunning}
              rows={1}
              className="input resize-none pr-12 max-h-32 leading-5"
              style={{ minHeight: '42px' }}
            />
          </div>
          <button
            onClick={handleSend}
            disabled={!input.trim() || isRunning}
            className="btn-primary p-2 shrink-0"
          >
            {isRunning ? <Square size={16} /> : <Send size={16} />}
          </button>
        </div>
        <div className="flex items-center justify-between mt-2">
          {isRunning && (
            <div className="flex items-center gap-1 text-xs text-blue-400">
              <span className="animate-pulse-dot">●</span>
              <span>Agent is working...</span>
            </div>
          )}
          {memoryInfo && !isRunning && (
            <div className="flex items-center gap-1 text-xs text-slate-500 ml-auto">
              <Brain size={11} />
              <span>{memoryInfo.shortTerm} turns · {memoryInfo.longTerm} facts in memory</span>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
