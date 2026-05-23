import logging
from typing import Callable
from langchain_core.messages import HumanMessage
from agent.state import AgentState
from agent.personality import PersonalityManager
from agent.nodes.planner import planner_node
from agent.nodes.executor import executor_node
from agent.nodes.skill_proposer import skill_proposer_node
from agent.nodes.reflector import reflector_node
from agent.nodes.model_router import model_router_node
from agent.nodes.memory_updater import memory_updater_node
from llm.client import LLMClient
from llm.models import DEFAULT_MODEL_KEY
from skills.executor import SkillExecutor
from skills.registry import SkillRegistry
from core.database import get_session
from persistence.memory_repo import MemoryRepository
from persistence.task_repo import TaskRepository
from models.enums import MemoryType
from models.mcp_server import MCPServerConfigORM
from sqlalchemy import select

logger = logging.getLogger("agent")
personality_mgr = PersonalityManager()


class AgentGraph:
    def __init__(self):
        self.skill_executor = SkillExecutor()
        self.skill_registry = SkillRegistry()
        self._llm_cache: dict[str, LLMClient] = {}

    def get_llm(self, model_key: str) -> LLMClient:
        if model_key not in self._llm_cache:
            self._llm_cache[model_key] = LLMClient(model_key)
        return self._llm_cache[model_key]

    async def _load_mcp_tools(self) -> tuple[list[str], list[str]]:
        """Return (active_tools, all_configured_tools).
        active_tools: capabilities from enabled servers only.
        all_configured_tools: capabilities from every server in DB (for gating checks).
        """
        try:
            async with get_session() as session:
                result = await session.execute(select(MCPServerConfigORM))
                servers = list(result.scalars().all())
                active: list[str] = []
                configured: list[str] = []
                for srv in servers:
                    caps = srv.capabilities or []
                    configured.extend(caps)
                    if srv.is_enabled:
                        active.extend(caps)
                return active, configured
        except Exception as e:
            logger.warning(f"[MCP] Could not load tools: {e}")
            return [], []

    async def _load_memory(self, session_id: str) -> tuple[list[dict], list[dict]]:
        short_term: list[dict] = []
        long_term: list[dict] = []
        try:
            async with get_session() as session:
                repo = MemoryRepository(session)
                turns = await repo.get_recent_turns(session_id, limit=10)
                short_term = [{"role": t.role, "content": t.content} for t in turns]
                semantic = await repo.list_by_type(MemoryType.SEMANTIC)
                long_term = [{"key": m.key, "value": str(m.value)[:200]} for m in semantic[:8]]
        except Exception as e:
            logger.warning(f"[MEMORY] Could not load memory: {e}")
        return short_term, long_term

    async def _audit(self, task_id: str, event_type: str, reasoning: str, data: dict, model: str | None = None):
        """Write one audit entry to the DB."""
        try:
            async with get_session() as db:
                repo = TaskRepository(db)
                await repo.add_audit_entry(task_id, event_type, reasoning, data, model)
        except Exception as e:
            logger.warning(f"[AUDIT] Could not write entry: {e}")

    async def run(
        self,
        task: str,
        session_id: str,
        task_id: str,
        model_key: str = DEFAULT_MODEL_KEY,
        personality: str = "focused",
        autonomy_level: int = 100,
        on_event: Callable[[dict], None] | None = None,
    ) -> dict:
        def emit(event: dict):
            if on_event:
                on_event(event)

        llm = self.get_llm(model_key)

        # Fast path: conversational messages skip the full agent loop
        if _is_conversational(task):
            emit({"type": "task_started", "task_id": task_id})
            _, long_term = await self._load_memory(session_id)
            context = "; ".join(m.get("value", "")[:80] for m in long_term[:3]) if long_term else ""
            prompt = f"{task}" + (f"\n\nContext from past interactions: {context}" if context else "")
            emit({"type": "thought", "content": "Direct response (conversational message)..."})
            async for chunk in llm.stream_chat([{"role": "user", "content": prompt}], temperature=0.7, max_tokens=512):
                emit({"type": "token", "content": chunk})
            emit({"type": "task_done", "summary": "Conversational reply."})
            await memory_updater_node(
                {"session_id": session_id, "task_id": task_id, "task_description": task,
                 "task_status": "completed", "completed_steps": [], "failed_steps": [],
                 "active_model": model_key, "personality_mode": personality,
                 "pending_skill_proposals": [], "thoughts": [], "step_results": {},
                 "active_mcp_servers": [], "configured_mcp_servers": []},
                task, None,
            )
            return {}

        # Create task record in DB
        try:
            async with get_session() as db:
                repo = TaskRepository(db)
                await repo.create_task(session_id, task, personality, model_key)
        except Exception as e:
            logger.warning(f"[AUDIT] create_task failed: {e}")

        await self._audit(task_id, "task_start", f"Task received: {task[:80]}", {"task": task, "model": model_key, "personality": personality}, model_key)

        # Load skills, memory, and MCP tool lists
        await self.skill_executor.load_approved_from_db()
        available_skills = self.skill_executor.get_available_skills()
        short_term, long_term = await self._load_memory(session_id)
        active_mcp_tools, configured_mcp_tools = await self._load_mcp_tools()

        if short_term:
            logger.info(f"[MEMORY] Loaded {len(short_term)} short-term turns, {len(long_term)} long-term facts")
            emit({"type": "memory_loaded", "short_term_count": len(short_term), "long_term_count": len(long_term)})

        state: AgentState = {
            "messages": [HumanMessage(content=task)],
            "session_id": session_id,
            "task_id": task_id,
            "task_description": task,
            "task_status": "planning",
            "autonomy_level": autonomy_level,
            "current_step_index": 0,
            "planned_steps": [],
            "completed_steps": [],
            "failed_steps": [],
            "personality_mode": personality,
            "active_model": model_key,
            "active_mcp_servers": active_mcp_tools,
            "configured_mcp_servers": configured_mcp_tools,
            "available_skills": available_skills,
            "pending_skill_proposals": [],
            "reflection_needed": False,
            "reflection_output": None,
            "model_switch_suggested": False,
            "suggested_model": None,
            "switch_reason": None,
            "thoughts": [],
            "last_error": None,
            "retry_count": 0,
            "max_retries": 2,
            "final_answer": None,
            "short_term_memory": short_term,
            "long_term_memory": long_term,
            "step_results": {},
        }

        mcp_info = f" · MCP: {', '.join(active_mcp_tools)}" if active_mcp_tools else ""
        emit({"type": "thought", "content": f"Model: {model_key} · Mode: {personality} · {len(available_skills)} skills{mcp_info}"})

        # Step 1: Model routing
        router_update = await model_router_node(state, {})
        state.update(router_update)
        if state.get("model_switch_suggested"):
            emit({"type": "model_suggestion", "model": state["suggested_model"], "reason": state["switch_reason"]})
            await self._audit(task_id, "model_suggestion", state["switch_reason"] or "", {"suggested": state["suggested_model"]}, model_key)

        # Step 2: Planning
        emit({"type": "thought", "content": "Planning steps..."})
        plan_update = await planner_node(state, llm)
        state.update(plan_update)

        for thought in plan_update.get("thoughts", []):
            emit({"type": "thought", "content": thought})

        if state["task_status"] == "failed":
            emit({"type": "error", "content": state.get("last_error", "Planning failed")})
            await self._audit(task_id, "plan_failed", state.get("last_error", ""), {}, model_key)
            await memory_updater_node(state, task, None)
            return state

        # Audit: plan created
        await self._audit(
            task_id, "plan_created",
            f"Created {len(state['planned_steps'])} steps",
            {"steps": [{"i": s["step_index"], "desc": s["description"], "skill": s.get("skill"), "mcp": s.get("mcp_tool")} for s in state["planned_steps"]]},
            model_key,
        )
        emit({"type": "plan", "steps": state["planned_steps"]})

        # Step 3: Execute steps
        max_steps = personality_mgr.get_max_steps(personality)
        iterations = 0

        while (
            state["current_step_index"] < len(state["planned_steps"])
            and iterations < max_steps
        ):
            iterations += 1
            step = state["planned_steps"][state["current_step_index"]]
            skill_name = step.get("skill")
            mcp_tool = step.get("mcp_tool")
            emit({"type": "step_start", "step": step, "skill": skill_name, "mcp_tool": mcp_tool})

            exec_update = await executor_node(state, self.skill_executor, llm)
            state.update(exec_update)

            for thought in exec_update.get("thoughts", []):
                emit({"type": "thought", "content": thought})

            # Emit MCP disabled suggestions so the frontend can show an enable button
            for suggestion in exec_update.get("mcp_suggestions", []):
                emit({"type": "mcp_suggestion", "server_name": suggestion["server_name"],
                      "display_name": suggestion["display_name"], "tool": suggestion["tool"]})

            # Find result of this step
            all_done = state.get("completed_steps", [])
            all_failed = state.get("failed_steps", [])
            executed = None
            for s in reversed(all_done):
                if s.get("step_index") == step.get("step_index"):
                    executed = s
                    break
            if not executed:
                for s in reversed(all_failed):
                    if s.get("step_index") == step.get("step_index"):
                        executed = s
                        break

            success = bool(executed and executed.get("status") == "completed")
            res = (executed or {}).get("result") or {}
            raw = res.get("result") or res.get("error") or (executed or {}).get("error") or ""
            result_snippet = str(raw)[:300]

            emit({
                "type": "step_result",
                "step_index": step.get("step_index", iterations - 1),
                "description": step.get("description", ""),
                "skill": skill_name,
                "mcp_tool": mcp_tool,
                "success": success,
                "result": result_snippet,
            })

            await self._audit(
                task_id,
                "skill_call" if skill_name else "mcp_call" if mcp_tool else "reasoning_step",
                f"{'✓' if success else '✗'} {step['description'][:80]}",
                {"skill": skill_name, "mcp_tool": mcp_tool, "success": success, "result": result_snippet[:200]},
                model_key,
            )

            # Skill proposal if needed
            missing = [s for s in state["failed_steps"] if s.get("skill") == "MISSING"]
            if missing:
                emit({"type": "thought", "content": "Skill gap detected — auto-proposing..."})
                prop_update = await skill_proposer_node(state, llm, self.skill_registry)
                state.update(prop_update)
                for thought in prop_update.get("thoughts", []):
                    emit({"type": "thought", "content": thought})
                for proposal in state.get("pending_skill_proposals", []):
                    emit({"type": "skill_proposal", "skill": proposal})
                    await self._audit(task_id, "skill_proposal", f"Proposed skill: {proposal.get('name')}", proposal, model_key)

        # Step 4: Synthesize final answer (streamed token by token)
        emit({"type": "thought", "content": "Synthesizing final answer..."})
        final_answer = await _synthesize_answer(state, llm, emit)
        state["final_answer"] = final_answer

        # Step 5: Reflect
        if personality_mgr.reflection_enabled(personality):
            emit({"type": "thought", "content": "Reflecting on execution..."})
            reflect_update = await reflector_node(state, llm)
            state.update(reflect_update)
            for thought in reflect_update.get("thoughts", []):
                emit({"type": "thought", "content": thought})
            await self._audit(task_id, "reflection", reflect_update.get("reflection_output", "")[:200], {}, model_key)

        # Step 5b: Post-task skill scan — propose skills for reusable reasoning patterns
        prop_update = await skill_proposer_node(state, llm, self.skill_registry)
        if prop_update.get("pending_skill_proposals"):
            new_proposals = [
                p for p in prop_update["pending_skill_proposals"]
                if p not in state.get("pending_skill_proposals", [])
            ]
            state.update(prop_update)
            for thought in prop_update.get("thoughts", []):
                emit({"type": "thought", "content": thought})
            for proposal in new_proposals:
                emit({"type": "skill_proposal", "skill": proposal})
                await self._audit(task_id, "skill_proposal", f"Post-task proposal: {proposal.get('name')}", proposal, model_key)

        # Step 6: Save memory
        await memory_updater_node(state, task, final_answer)

        await self._audit(
            task_id, "task_complete",
            _build_summary(state),
            {"completed": len(state.get("completed_steps", [])), "failed": len(state.get("failed_steps", []))},
            model_key,
        )

        # Step 7: Proactive follow-up suggestions
        suggestions = await _generate_suggestions(state, llm)
        if suggestions:
            emit({"type": "suggestions", "items": suggestions})

        emit({"type": "task_done", "summary": _build_summary(state)})
        return state


async def _synthesize_answer(state: AgentState, llm: LLMClient, emit=None) -> str:
    completed = state.get("completed_steps", [])
    results = []
    for s in completed:
        result = s.get("result", {})
        if result and result.get("result") and str(result["result"]) not in ("Completed via reasoning", "Reasoning step — completed via LLM"):
            results.append(f"- {s['description']}: {str(result['result'])[:300]}")

    context = "\n".join(results) if results else "Task completed via reasoning (no external tool results)."

    memory_context = ""
    if state.get("long_term_memory"):
        facts = "; ".join(m.get("value", "")[:100] for m in state["long_term_memory"][:3])
        memory_context = f"\nBackground knowledge: {facts}"

    prompt = f"""Based on the following tool results, provide a clear and helpful answer to the user's task.

Task: {state['task_description']}{memory_context}

Tool Results:
{context}

Provide a comprehensive, well-structured response:"""

    try:
        full = ""
        async for chunk in llm.stream_chat(
            [{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=2048,
        ):
            full += chunk
            if emit:
                emit({"type": "token", "content": chunk})
        return full
    except Exception as e:
        logger.error(f"Failed to synthesize answer: {e}")
        fallback = context or "Task completed."
        if emit:
            emit({"type": "token", "content": fallback})
        return fallback


import json as _json

async def _generate_suggestions(state: AgentState, llm: LLMClient) -> list[str]:
    """Generate 3 short proactive follow-up suggestions based on the completed task."""
    try:
        completed_summary = "; ".join(
            s.get("description", "")[:60] for s in state.get("completed_steps", [])[:4]
        )
        prompt = f"""Task just completed: {state['task_description']}
Steps taken: {completed_summary}

Suggest exactly 3 short follow-up tasks the user might want to do next.
Each must be a single actionable sentence under 10 words.
Return ONLY a JSON array of 3 strings: ["...", "...", "..."]"""

        raw = await llm.chat(
            [{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=150,
        )
        start, end = raw.find('['), raw.rfind(']') + 1
        if start != -1:
            return _json.loads(raw[start:end])[:3]
    except Exception:
        pass
    return []


def _build_summary(state: AgentState) -> str:
    completed = state.get("completed_steps", [])
    failed = state.get("failed_steps", [])
    return f"{len(completed)} steps done, {len(failed)} failed."


_TASK_VERBS = {
    'search', 'find', 'get', 'write', 'create', 'calculate', 'make', 'show',
    'list', 'generate', 'fetch', 'download', 'run', 'execute', 'build', 'code',
    'analyze', 'summarize', 'translate', 'convert', 'read', 'save', 'delete',
    'send', 'open', 'close', 'check', 'compare', 'explain', 'describe', 'draw',
    'plot', 'format', 'parse', 'extract', 'scrape', 'install', 'test', 'fix',
}

_CONVERSATIONAL_PHRASES = {
    'hello', 'hi', 'hey', 'thanks', 'thank you', 'ok', 'okay', 'sure',
    'good', 'great', 'bye', 'goodbye', 'how are you', "what's up", 'cool',
    'nice', 'awesome', 'perfect', 'got it', 'understood', 'noted',
    'yes', 'no', 'yep', 'nope', 'alright', 'sounds good', 'what can you do',
}


def _is_conversational(task: str) -> bool:
    """Return True for greetings/thanks/short non-task messages that don't need agent planning."""
    normalized = task.lower().strip().rstrip('!?.')
    if normalized in _CONVERSATIONAL_PHRASES:
        return True
    words = normalized.split()
    if len(words) > 8:
        return False
    return not any(w in _TASK_VERBS for w in words)
