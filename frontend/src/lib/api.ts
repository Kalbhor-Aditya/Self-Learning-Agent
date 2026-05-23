const BASE = 'http://localhost:8000';

async function req<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, options);
  if (!res.ok) throw new Error(`${res.status} ${res.statusText}`);
  return res.json();
}

export const api = {
  health: () => req<{ status: string }>('/api/health'),
  models: () => req<{ key: string; display_name: string; license: string; strengths: string[] }[]>('/api/models'),

  skills: {
    list: (status?: string) => req<Skill[]>(`/api/skills${status ? `?status=${status}` : ''}`),
    pending: () => req<Skill[]>('/api/skills/pending'),
    builtins: () => req<BuiltinSkill[]>('/api/skills/builtins'),
    approve: (id: string) => req<{ status: string }>(`/api/skills/${id}/approve`, { method: 'POST' }),
    reject: (id: string) => req<{ status: string }>(`/api/skills/${id}/reject`, { method: 'POST' }),
    pollQueue: () => req<{ has_item: boolean; skill: SkillProposal | null }>('/api/skills/queue/poll'),
  },

  mcp: {
    list: () => req<MCPServer[]>('/api/mcp'),
    toggle: (name: string, enabled: boolean) =>
      req<{ status: string }>(`/api/mcp/${name}/toggle`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ enabled }),
      }),
  },

  audit: {
    tasks: () => req<TaskSummary[]>('/api/audit'),
    entries: (taskId: string) => req<AuditEntry[]>(`/api/audit/${taskId}`),
  },

  logs: {
    snapshot: () => req<{ logs: LogEntry[] }>('/api/logs'),
  },

  files: {
    downloadUrl: (path: string) => `${BASE}/api/files/download?path=${encodeURIComponent(path)}`,
  },
};

export interface Skill {
  id: string;
  name: string;
  description: string;
  code: string;
  status: string;
  version: number;
  confidence_score: number;
  usage_count: number;
  success_count: number;
  failure_count: number;
  success_rate: number;
  parent_skill_ids: string[];
  is_composite: boolean;
  tags: string[];
  created_by: string;
  proposed_by_model: string | null;
  sandbox_output: string | null;
  sandbox_error: string | null;
  sandbox_duration_ms: number | null;
  created_at: string;
  approved_at: string | null;
}

export interface BuiltinSkill {
  name: string;
  description: string;
  args: string;
  tags: string[];
  is_builtin: true;
}

export interface SkillProposal {
  id: string;
  name: string;
  description: string;
  code: string;
  tags: string[];
  sandbox_output: string | null;
  proposed_by_model: string | null;
  confidence_score: number;
}

export interface MCPServer {
  id: string;
  name: string;
  display_name: string;
  server_type: string;
  is_enabled: boolean;
  capabilities: string[];
  health_status: string;
  error_message: string | null;
}

export interface AuditEntry {
  id: string;
  task_id: string;
  event_type: string;
  reasoning: string | null;
  data: Record<string, unknown>;
  model_at_time: string | null;
  timestamp: string;
}

export interface TaskSummary {
  id: string;
  user_message: string;
  status: string;
  model_used: string | null;
  personality_mode: string | null;
  started_at: string | null;
  duration_ms: number | null;
}

export interface LogEntry {
  ts: string;
  logger: string;
  level: string;
  msg: string;
}
