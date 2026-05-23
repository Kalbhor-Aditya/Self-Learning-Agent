import logging
from datetime import datetime
from pathlib import Path
from core.database import get_session
from persistence.memory_repo import MemoryRepository
from persistence.task_repo import TaskRepository
from models.enums import MemoryType
from agent.state import AgentState

logger = logging.getLogger("memory")

PROGRESS_FILE = Path("C:/Users/adity/OneDrive/Desktop/Agents/.claude/progress.md")


async def memory_updater_node(state: AgentState, user_message: str | None = None, assistant_message: str | None = None) -> dict:
    task_id = state.get("task_id")
    session_id = state.get("session_id")
    logger.info(f"[MEMORY_UPDATER] Saving memory for task {task_id}")

    async with get_session() as session:
        mem_repo = MemoryRepository(session)
        task_repo = TaskRepository(session)

        # Save conversation turns (short-term memory)
        if session_id:
            if user_message:
                await mem_repo.save_turn(session_id, "user", user_message)
                logger.debug(f"[MEMORY] Saved user turn for session {session_id[:8]}")
            if assistant_message:
                await mem_repo.save_turn(session_id, "assistant", assistant_message, state.get("active_model"))
                logger.debug(f"[MEMORY] Saved assistant turn for session {session_id[:8]}")

        # Save episodic memory — what steps were taken
        completed = state.get("completed_steps", [])
        if completed:
            skills_used = list(set(s.get("skill") for s in completed if s.get("skill")))
            await mem_repo.store(
                MemoryType.EPISODIC,
                f"task:{task_id}:steps",
                {
                    "task": state["task_description"][:120],
                    "steps": [{"desc": s.get("description"), "skill": s.get("skill")} for s in completed],
                    "skills_used": skills_used,
                },
                task_id=task_id,
            )

        # Save semantic memory — reflection insights become long-term facts
        reflection = state.get("reflection_output")
        if reflection:
            await mem_repo.store(
                MemoryType.SEMANTIC,
                f"reflection:{task_id}",
                {"reflection": reflection, "task": state["task_description"][:100]},
                task_id=task_id,
            )

        # Extract and persist key facts from this task as long-term memory
        if completed and state.get("final_answer"):
            answer_snippet = (state["final_answer"] or "")[:200]
            await mem_repo.store(
                MemoryType.SEMANTIC,
                f"fact:{task_id}",
                f"Task: {state['task_description'][:80]} → {answer_snippet}",
                task_id=task_id,
            )

        # Update task status
        result_summary = _build_summary(state)
        await task_repo.update_status(task_id, "completed", result_summary)

    # Update progress.md
    _update_progress_file(state)

    logger.info("[MEMORY_UPDATER] Done — short-term and long-term memory updated")
    return {"task_status": "completed"}


def _build_summary(state: AgentState) -> str:
    completed = state.get("completed_steps", [])
    failed = state.get("failed_steps", [])
    skills = list(set(s.get("skill") for s in completed if s.get("skill")))
    return (
        f"Completed {len(completed)} steps, {len(failed)} failed. "
        f"Skills used: {', '.join(skills) or 'none'}."
    )


def _update_progress_file(state: AgentState):
    try:
        existing = PROGRESS_FILE.read_text(encoding="utf-8") if PROGRESS_FILE.exists() else ""

        completed = state.get("completed_steps", [])
        failed = state.get("failed_steps", [])
        skills = list(set(s.get("skill") for s in completed if s.get("skill")))
        proposals = state.get("pending_skill_proposals", [])

        entry = f"""
---
### Task Log — {datetime.utcnow().strftime('%Y-%m-%d %H:%M')} UTC
**Task**: {state['task_description'][:120]}
**Model**: {state.get('active_model', 'unknown')} | **Mode**: {state.get('personality_mode', 'unknown')}
**Steps**: {len(completed)} completed, {len(failed)} failed
**Skills used**: {', '.join(skills) or 'none'}
**New skills proposed**: {len(proposals)} ({', '.join(p.get('name', '') for p in proposals) or 'none'})
**Status**: {state.get('task_status', 'unknown')}
"""

        marker = "## Completed Tasks Log"
        if marker in existing:
            idx = existing.find(marker) + len(marker)
            new_content = existing[:idx] + entry + existing[idx:]
        else:
            new_content = existing + entry

        PROGRESS_FILE.write_text(new_content, encoding="utf-8")
        logger.debug("Updated progress.md")
    except Exception as e:
        logger.error(f"Failed to update progress.md: {e}")
