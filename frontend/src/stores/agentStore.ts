import { create } from 'zustand';
import { SkillProposal } from '../lib/websocket';

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  task_id?: string;
  timestamp: Date;
  steps?: ExecutedStep[];
}

export interface ExecutedStep {
  step_index: number;
  description: string;
  skill: string | null;
  mcp_tool: string | null;
  success: boolean;
  result: string;
}

interface AgentStore {
  // Settings
  model: string;
  personality: string;
  autonomyLevel: number;
  setModel: (m: string) => void;
  setPersonality: (p: string) => void;
  setAutonomyLevel: (n: number) => void;

  // Chat
  messages: ChatMessage[];
  streamingContent: string;
  currentSteps: ExecutedStep[];
  isRunning: boolean;
  currentTaskId: string | null;
  addMessage: (msg: Omit<ChatMessage, 'id' | 'timestamp'>) => void;
  appendStream: (chunk: string) => void;
  finalizeStream: (taskId?: string) => void;
  addExecutedStep: (step: ExecutedStep) => void;
  setRunning: (v: boolean) => void;
  setCurrentTaskId: (id: string | null) => void;
  clearMessages: () => void;

  // Memory info
  memoryInfo: { shortTerm: number; longTerm: number } | null;
  setMemoryInfo: (info: { shortTerm: number; longTerm: number } | null) => void;

  // Thoughts
  thoughts: string[];
  addThought: (t: string) => void;
  clearThoughts: () => void;

  // Model suggestion
  modelSuggestion: { model: string; reason: string } | null;
  setModelSuggestion: (s: { model: string; reason: string } | null) => void;

  // Skill proposals (live, from WS)
  pendingSkillProposals: SkillProposal[];
  addSkillProposal: (p: SkillProposal) => void;
  removeSkillProposal: (name: string) => void;

  // Proactive suggestions
  suggestions: string[];
  setSuggestions: (s: string[]) => void;

  // MCP disabled suggestions
  mcpSuggestions: { server_name: string; display_name: string; tool: string }[];
  addMcpSuggestion: (s: { server_name: string; display_name: string; tool: string }) => void;
  clearMcpSuggestions: () => void;

  // WS connection
  connected: boolean;
  setConnected: (v: boolean) => void;
}

export const useAgentStore = create<AgentStore>((set, get) => ({
  model: 'llama3.3-70b',
  personality: 'focused',
  autonomyLevel: 100,
  setModel: (m) => set({ model: m }),
  setPersonality: (p) => set({ personality: p }),
  setAutonomyLevel: (n) => set({ autonomyLevel: n }),

  messages: [],
  streamingContent: '',
  currentSteps: [],
  isRunning: false,
  currentTaskId: null,
  addMessage: (msg) =>
    set((s) => ({
      messages: [
        ...s.messages,
        { ...msg, id: crypto.randomUUID(), timestamp: new Date() },
      ],
    })),
  appendStream: (chunk) => set((s) => ({ streamingContent: s.streamingContent + chunk })),
  finalizeStream: (taskId) => {
    const { streamingContent, currentSteps, messages } = get();
    const content = streamingContent.trim();
    // Always clear steps; only create a message if there's content
    if (content) {
      set({
        messages: [
          ...messages,
          {
            id: crypto.randomUUID(),
            role: 'assistant',
            content,
            task_id: taskId,
            timestamp: new Date(),
            steps: [...currentSteps],
          },
        ],
        streamingContent: '',
        currentSteps: [],
      });
    } else {
      set({ currentSteps: [], streamingContent: '' });
    }
  },
  addExecutedStep: (step) =>
    set((s) => ({ currentSteps: [...s.currentSteps, step] })),
  setRunning: (v) => set({ isRunning: v }),
  setCurrentTaskId: (id) => set({ currentTaskId: id }),
  clearMessages: () => set({ messages: [], streamingContent: '', thoughts: [], currentSteps: [], suggestions: [] }),

  memoryInfo: null,
  setMemoryInfo: (info) => set({ memoryInfo: info }),

  thoughts: [],
  addThought: (t) => set((s) => ({ thoughts: [...s.thoughts.slice(-50), t] })),
  clearThoughts: () => set({ thoughts: [] }),

  modelSuggestion: null,
  setModelSuggestion: (s) => set({ modelSuggestion: s }),

  pendingSkillProposals: [],
  addSkillProposal: (p) =>
    set((s) => ({
      pendingSkillProposals: s.pendingSkillProposals.some((x) => x.name === p.name)
        ? s.pendingSkillProposals
        : [...s.pendingSkillProposals, p],
    })),
  removeSkillProposal: (name) =>
    set((s) => ({ pendingSkillProposals: s.pendingSkillProposals.filter((p) => p.name !== name) })),

  suggestions: [],
  setSuggestions: (s) => set({ suggestions: s }),

  mcpSuggestions: [],
  addMcpSuggestion: (s) =>
    set((st) => ({
      mcpSuggestions: st.mcpSuggestions.some((x) => x.server_name === s.server_name)
        ? st.mcpSuggestions
        : [...st.mcpSuggestions, s],
    })),
  clearMcpSuggestions: () => set({ mcpSuggestions: [] }),

  connected: false,
  setConnected: (v) => set({ connected: v }),
}));
