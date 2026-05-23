export type AgentEvent =
  | { type: 'thought'; content: string }
  | { type: 'token'; content: string }
  | { type: 'step_start'; step: Step; skill: string | null; mcp_tool: string | null }
  | { type: 'step_result'; step_index: number; description: string; skill: string | null; mcp_tool: string | null; success: boolean; result: string }
  | { type: 'plan'; steps: Step[] }
  | { type: 'memory_loaded'; short_term_count: number; long_term_count: number }
  | { type: 'skill_proposal'; skill: SkillProposal }
  | { type: 'model_suggestion'; model: string; reason: string }
  | { type: 'suggestions'; items: string[] }
  | { type: 'mcp_suggestion'; server_name: string; display_name: string; tool: string }
  | { type: 'task_started'; task_id: string }
  | { type: 'task_done'; summary: string }
  | { type: 'error'; content: string }
  | { type: 'pong' };

export interface Step {
  step_index: number;
  description: string;
  skill: string | null;
  status: string;
}

export interface SkillProposal {
  skill_id?: string;
  name: string;
  status?: string;
}

export class AgentWebSocket {
  private ws: WebSocket | null = null;
  private listeners: ((e: AgentEvent) => void)[] = [];
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private shouldReconnect = true;

  connect(url = `ws://localhost:8000/ws/chat?session_id=${localStorage.getItem('agent_session_id') || 'default'}`) {
    // Guard against React StrictMode double-mount creating two connections
    if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) {
      return;
    }
    this.shouldReconnect = true;
    this.ws = new WebSocket(url);

    this.ws.onopen = () => {
      console.log('[WS] Connected');
      this.startPing();
    };

    this.ws.onmessage = (e) => {
      try {
        const event = JSON.parse(e.data) as AgentEvent;
        this.listeners.forEach((l) => l(event));
      } catch {
        console.error('[WS] Parse error', e.data);
      }
    };

    this.ws.onclose = () => {
      console.log('[WS] Disconnected');
      if (this.shouldReconnect) {
        this.reconnectTimer = setTimeout(() => this.connect(url), 3000);
      }
    };

    this.ws.onerror = (e) => console.error('[WS] Error', e);
  }

  private pingInterval: ReturnType<typeof setInterval> | null = null;

  private startPing() {
    this.pingInterval = setInterval(() => {
      if (this.ws?.readyState === WebSocket.OPEN) {
        this.ws.send(JSON.stringify({ type: 'ping' }));
      }
    }, 25000);
  }

  send(data: object) {
    if (this.ws?.readyState === WebSocket.OPEN) {
      this.ws.send(JSON.stringify(data));
    }
  }

  on(listener: (e: AgentEvent) => void) {
    this.listeners.push(listener);
    return () => { this.listeners = this.listeners.filter((l) => l !== listener); };
  }

  disconnect() {
    this.shouldReconnect = false;
    if (this.reconnectTimer) clearTimeout(this.reconnectTimer);
    if (this.pingInterval) clearInterval(this.pingInterval);
    this.ws?.close();
  }

  get isConnected() {
    return this.ws?.readyState === WebSocket.OPEN;
  }
}

function getOrCreateSessionId(): string {
  let id = localStorage.getItem('agent_session_id');
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem('agent_session_id', id);
  }
  return id;
}

export const wsClient = new AgentWebSocket();
// Connect once at module load with a stable session_id stored in localStorage
wsClient.connect(`ws://localhost:8000/ws/chat?session_id=${getOrCreateSessionId()}`);
