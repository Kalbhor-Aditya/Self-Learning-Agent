import json
import logging
from llm.client import LLMClient
from llm.prompts.reflection import REFLECTION_PROMPT
from agent.state import AgentState

logger = logging.getLogger("agent")


async def reflector_node(state: AgentState, llm: LLMClient) -> dict:
    logger.info(f"[REFLECTOR] Reflecting on task: {state['task_description'][:60]}")

    completed = state.get("completed_steps", [])
    failed = state.get("failed_steps", [])

    prompt = REFLECTION_PROMPT.format(
        task_description=state["task_description"],
        status=state.get("task_status", "unknown"),
        completed_steps=[s.get("description", "") for s in completed],
        failed_steps=[s.get("description", "") + " → " + (s.get("error") or "") for s in failed],
        skills_used=list(set(s.get("skill") for s in completed if s.get("skill"))),
    )

    try:
        response = await llm.chat(
            [{"role": "user", "content": prompt}],
            temperature=0.4,
            max_tokens=1024,
        )

        start = response.find("{")
        end = response.rfind("}") + 1
        reflection = json.loads(response[start:end]) if start != -1 else {"summary": response, "proposed_skills": []}

        logger.info(f"[REFLECTOR] Reflection summary: {reflection.get('summary', '')[:100]}")

        thoughts = list(state.get("thoughts", []))
        thoughts.append(f"Reflection: {reflection.get('summary', '')}")

        return {
            "reflection_output": json.dumps(reflection),
            "task_status": "completed",
            "thoughts": thoughts,
        }
    except Exception as e:
        logger.error(f"[REFLECTOR] Error: {e}")
        return {
            "reflection_output": None,
            "task_status": "completed",
        }
