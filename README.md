# Autonomous AI Agent System

A self-learning AI agent that accepts natural language tasks, executes them step-by-step, detects capability gaps, and writes its own new tools — which a human approves before they're used.

---

## Quick Start

```powershell
# 1. Add your Groq API key to .env
#    Get one free at https://console.groq.com
GROQ_API_KEY=your_key_here

# 2. Install backend
cd backend
pip install -r requirements.txt
pip install uv

# 3. Install frontend
cd ../frontend
npm install

# 4. Run (two terminals)
cd backend && python main.py       # http://localhost:8000
cd frontend && npm run dev         # http://localhost:5173
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + TypeScript + Vite |
| Styling | Tailwind CSS |
| State | Zustand |
| Backend | FastAPI + Python |
| Agent | LangGraph |
| Database | SQLite + SQLAlchemy (async) |
| LLMs | Groq (free) + OpenRouter |
| MCP Tools | uvx (Python subprocess) |

---

## Techniques Used

### 1. Agentic Loop (LangGraph)
The agent runs as a **graph of nodes** — not a single LLM call. Each node does one job: plan, execute, propose a skill, reflect, update memory. Nodes pass state via a shared `AgentState` TypedDict, and the graph decides which node runs next based on the result.

```
Model Router → Planner → Executor (per step) → Skill Proposer → Reflector → Memory Updater
```

### 2. Autonomous Skill Discovery
When the agent hits a capability gap it can't handle with existing tools, the **Skill Proposer** node asks the LLM to write a Python `run(args) → dict` function. The code goes through:
1. **AST Validation** — static analysis blocks `eval`, `exec`, `os.system`, unsafe imports
2. **Sandbox Execution** — `exec()` in an isolated namespace with a timeout
3. **Human Approval Queue** — skill appears in the UI; you approve or reject

Approved skills are cached in memory and reloaded from the DB on restart.

### 3. WebSocket Streaming
A persistent two-way WebSocket connection (`/ws/chat`) streams every agent event to the browser in real time — thoughts, step results, LLM tokens, skill proposals, MCP suggestions. Uses Python's `AsyncOpenAI` client with `async for chunk in stream` to avoid blocking the event loop between tokens.

### 4. Adaptive Model Routing
The **Model Router** node reads task keywords and picks the best free LLM for the job — e.g. DeepSeek R1 for reasoning, Llama 3.3 70B for general tasks, Llama 3.1 8B for fast/simple replies. A suggestion banner appears in the UI; you can accept or ignore it.

### 5. Skill DNA Tracking
Every skill tracks live stats: `usage_count`, `success_rate`, `failure_count`, and a `confidence_score` that combines all three. Displayed as a badge in the Skills UI so you can see which skills are reliable vs. degrading.

### 6. Three-Layer Memory
| Layer | What it stores | Lifetime |
|-------|---------------|---------|
| Short-term | Last 6 conversation turns | Per session |
| Episodic | Steps taken in each task | Persistent |
| Semantic | Reflections and learned facts | Persistent |

All stored in SQLite, retrieved at the start of each task and injected into the planner's prompt as context — so the agent remembers past interactions across restarts.

### 7. MCP (Model Context Protocol)
External tools (web fetch, git, filesystem, memory graph, sequential thinking) run as **subprocesses** via `uvx`. They expose a standard tool interface the agent can call. Toggling a server OFF in the UI kills the subprocess and **gates** any skills that depend on it — the agent can't silently fall back; it shows a visible suggestion to re-enable.

### 8. Personality Modes
Three modes change agent behavior at runtime:

| Mode | Temp Multiplier | Max Steps | Reflection |
|------|----------------|-----------|-----------|
| Focused | ×0.5 | 5 | Off |
| Creative | ×1.8 | 15 | On |
| Analytical | ×0.7 | 20 | On |

Temperature controls LLM creativity — low = predictable, high = exploratory.

### 9. Audit Trail
Every agent decision (task start, plan created, skill call, model suggestion, skill approval) is written to the `audit_entries` table with timestamp, event type, and stated reasoning. Viewable in the Audit tab.

### 10. Session Persistence
`session_id` is stored in `localStorage` and sent as a WebSocket query param on every connect. The backend reuses the same conversation history for that session — no context lost on page refresh or backend restart.

---

## Project Structure

```
Agents/
├── backend/
│   ├── agent/          ← LangGraph nodes + state + graph
│   ├── skills/         ← Built-in skills + registry + sandbox
│   ├── llm/            ← LLM client + model routing
│   ├── mcp/            ← MCP server lifecycle management
│   ├── api/            ← WebSocket + REST endpoints
│   ├── persistence/    ← DB repositories
│   └── models/         ← SQLAlchemy ORM models
└── frontend/
    ├── src/components/ ← Chat, Skills, MCP, Layout UI
    ├── src/pages/      ← Skills, MCP, Logs, Audit pages
    ├── src/stores/     ← Zustand global state
    └── src/lib/        ← WebSocket client + REST API
```

---

## Pages

| Page | What you see |
|------|-------------|
| **Chat** | Send tasks, watch live thought stream + step trace, get follow-up suggestions |
| **Skills** | Pre-built skills, approved AI skills (with DNA stats), pending approvals |
| **MCP** | Toggle external tool servers on/off with health status |
| **Logs** | Real-time structured backend log stream |
| **Audit** | Full decision trail — every action the agent took and why |
