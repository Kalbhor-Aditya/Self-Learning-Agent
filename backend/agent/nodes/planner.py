import json
import logging
from langchain_core.messages import HumanMessage, SystemMessage
from llm.client import LLMClient
from llm.prompts.system import PERSONALITY_PROMPTS, PLANNING_PROMPT, SKILL_SCHEMAS
from agent.state import AgentState, Step
from agent.personality import PersonalityManager

logger = logging.getLogger("agent")
personality_mgr = PersonalityManager()


async def planner_node(state: AgentState, llm: LLMClient) -> dict:
    logger.info(f"[PLANNER] Planning task: {state['task_description'][:80]}")

    mode = state.get("personality_mode", "focused")
    config = personality_mgr.get_config(mode)
    max_steps = config["max_steps"]

    system_prompt = PERSONALITY_PROMPTS.get(mode, PERSONALITY_PROMPTS["focused"])

    # Build memory context block
    memory_parts = []
    short_term = state.get("short_term_memory", [])
    long_term = state.get("long_term_memory", [])
    if long_term:
        facts = "\n".join(f"- {m.get('value', '')}" for m in long_term[:5])
        memory_parts.append(f"Long-term memory (facts from past tasks):\n{facts}")
    if short_term:
        turns = "\n".join(
            f"  {t['role'].upper()}: {str(t.get('content',''))[:150]}"
            for t in short_term[-6:]
        )
        memory_parts.append(f"Recent conversation context:\n{turns}")
    memory_context = "\n\n".join(memory_parts) if memory_parts else ""

    # Build schema string for each available skill
    skill_names = state.get("available_skills", [])
    schema_lines = []
    for name in skill_names:
        schema = SKILL_SCHEMAS.get(name, f"args: {{...}}")
        schema_lines.append(f"- {name}: {schema}")
    skills_with_schemas = "\n".join(schema_lines) if schema_lines else "none"

    planning_prompt = PLANNING_PROMPT.format(
        available_skills_with_schemas=skills_with_schemas,
        mcp_tools=", ".join(state.get("active_mcp_servers", [])) or "none",
        personality=mode,
        task_description=state["task_description"],
        memory_context=memory_context,
    )

    # Memory context is already embedded inside planning_prompt — do NOT re-add turns
    # as conversation history or the LLM will try to re-execute previous tasks.
    messages: list[dict] = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": planning_prompt},
    ]

    base_temp = llm.model_config.get("default_temperature", 0.4)
    temperature = personality_mgr.get_temperature(mode, base_temp)

    thought = f"Planning with {mode} mode (max {max_steps} steps)..."
    logger.info(f"[PLANNER] {thought}")

    try:
        response = await llm.chat(messages, temperature=temperature, max_tokens=2048)
        logger.debug(f"[PLANNER] Raw response: {response[:200]}")

        # Parse JSON steps from response
        planned_steps = _parse_steps(response, max_steps)
        logger.info(f"[PLANNER] Generated {len(planned_steps)} steps")

        thoughts = list(state.get("thoughts", []))
        skills_in_plan = [s.get("skill") for s in planned_steps if s.get("skill") and s.get("skill") != "MISSING"]
        thoughts.append(f"Plan: {len(planned_steps)} steps · tools: {', '.join(set(skills_in_plan)) or 'none'}")

        return {
            "planned_steps": planned_steps,
            "task_status": "executing",
            "current_step_index": 0,
            "thoughts": thoughts,
        }
    except Exception as e:
        logger.error(f"[PLANNER] Error: {e}")
        return {
            "planned_steps": [],
            "task_status": "failed",
            "last_error": str(e),
            "thoughts": list(state.get("thoughts", [])) + [f"Planning failed: {e}"],
        }


def _parse_steps(response: str, max_steps: int) -> list[Step]:
    # Extract JSON array from response
    start = response.find("[")
    end = response.rfind("]") + 1
    if start == -1 or end == 0:
        # Fallback: treat entire response as single step
        return [Step(
            step_index=0,
            description=response[:200],
            skill=None,
            mcp_tool=None,
            args={},
            status="pending",
            result=None,
            error=None,
            step_id=None,
        )]

    try:
        raw_steps = json.loads(response[start:end])
        steps = []
        for i, raw in enumerate(raw_steps[:max_steps]):
            steps.append(Step(
                step_index=raw.get("step_index", i),
                description=raw.get("description", ""),
                skill=raw.get("skill"),
                mcp_tool=raw.get("mcp_tool"),
                args=raw.get("args", {}),
                status="pending",
                result=None,
                error=None,
                step_id=None,
            ))
        return steps
    except json.JSONDecodeError:
        logger.warning("[PLANNER] Could not parse JSON steps, using fallback")
        return [Step(
            step_index=0,
            description="Complete the task as described",
            skill=None,
            mcp_tool=None,
            args={"task": ""},
            status="pending",
            result=None,
            error=None,
            step_id=None,
        )]
