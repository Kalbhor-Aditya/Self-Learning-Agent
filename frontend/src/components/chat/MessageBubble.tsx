import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { User, Bot, Download } from 'lucide-react';
import { ChatMessage } from '../../stores/agentStore';
import { StepTrace } from './StepTrace';

interface Props {
  message: ChatMessage;
}

// Detect file paths written by agent (output/ dir or absolute paths with common extensions)
const FILE_PATTERN = /(?:File written:|Appended to:|output[\\/])([^\s"'<>]+\.(?:txt|md|py|js|ts|json|csv|html|xml|yaml|yml|log|pdf))/gi;

function extractFilePaths(content: string): string[] {
  const paths: string[] = [];
  let m: RegExpExecArray | null;
  const re = new RegExp(FILE_PATTERN.source, 'gi');
  while ((m = re.exec(content)) !== null) {
    const p = m[1].trim();
    if (!paths.includes(p)) paths.push(p);
  }
  return paths;
}

export function MessageBubble({ message }: Props) {
  const isUser = message.role === 'user';
  const filePaths = isUser ? [] : extractFilePaths(message.content);

  return (
    <div className={`flex gap-3 ${isUser ? 'flex-row-reverse' : ''} animate-fade-in`}>
      {/* Avatar */}
      <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 ${isUser ? 'bg-blue-600' : 'bg-slate-700'}`}>
        {isUser ? <User size={14} /> : <Bot size={14} />}
      </div>

      {/* Content */}
      <div className={`max-w-[80%] ${isUser ? 'items-end' : 'items-start'} flex flex-col gap-1`}>
        <div className={`rounded-2xl px-4 py-3 ${isUser ? 'bg-blue-600 text-white rounded-tr-sm' : 'bg-[#1c2333] border border-slate-700/50 rounded-tl-sm'}`}>
          {isUser ? (
            <p className="text-sm">{message.content}</p>
          ) : (
            <div>
              {/* Inline step trace above the answer */}
              {message.steps && message.steps.length > 0 && (
                <StepTrace steps={message.steps} collapsed={false} />
              )}
              <div className="prose-agent">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {message.content}
                </ReactMarkdown>
              </div>

              {/* File download buttons for agent-created files */}
              {filePaths.length > 0 && (
                <div className="mt-3 flex flex-wrap gap-2 border-t border-slate-700/40 pt-3">
                  {filePaths.map((fp) => (
                    <a
                      key={fp}
                      href={`http://localhost:8000/api/files/download?path=${encodeURIComponent(fp)}`}
                      download
                      className="flex items-center gap-1.5 text-xs bg-blue-600/15 border border-blue-500/30 text-blue-300 rounded-lg px-3 py-1.5 hover:bg-blue-600/25 transition-colors"
                    >
                      <Download size={11} />
                      {fp.split(/[\\/]/).pop()}
                    </a>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
        <span className="text-xs text-slate-600">
          {message.timestamp.toLocaleTimeString()}
        </span>
      </div>
    </div>
  );
}
