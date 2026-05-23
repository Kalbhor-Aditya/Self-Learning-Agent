import json
import logging
from llm.client import LLMClient
from llm.prompts.skill_generation import SKILL_GENERATION_PROMPT, SKILL_METADATA_PROMPT
from skills.registry import SkillRegistry
from models.skill import SkillCreate
from agent.state import AgentState

logger = logging.getLogger("skill")


SKILL_WORTHINESS_PROMPT = """You are evaluating whether a task step that was handled by LLM reasoning
should be turned into a reusable, automatable skill.

Task the agent was doing: {task_description}
Step description: {step_description}

A step is worth turning into a skill if ALL of the following are true:
1. It is a deterministic, repeatable operation (same input → same output type)
2. It can be fully automated as code without open-ended judgment
3. It would be useful across many different tasks, not just this one
4. It has clear, well-defined inputs and outputs

A step is NOT worth turning into a skill if:
- It requires understanding context or judgment (e.g. "write an essay", "explain this concept")
- It is too broad or vague to automate
- It is a one-off task specific to this request only

Respond with JSON only:
{{"should_become_skill": true/false, "reason": "one sentence"}}"""


async def _should_become_skill(step: dict, task_description: str, llm: LLMClient) -> bool:
    """Ask the LLM whether a reasoning step is worth automating as a skill."""
    try:
        response = await llm.chat(
            [{"role": "user", "content": SKILL_WORTHINESS_PROMPT.format(
                task_description=task_description,
                step_description=step.get("description", ""),
            )}],
            temperature=0.2,
            max_tokens=128,
        )
        start, end = response.find("{"), response.rfind("}") + 1
        if start != -1:
            import json as _json
            result = _json.loads(response[start:end])
            return bool(result.get("should_become_skill", False))
    except Exception:
        pass
    return False


async def skill_proposer_node(state: AgentState, llm: LLMClient, registry: SkillRegistry) -> dict:
    failed_steps = state.get("failed_steps", [])
    missing_steps = [s for s in failed_steps if s.get("skill") == "MISSING" or "skill" in str(s.get("error", ""))]

    # Let the LLM evaluate completed reasoning steps for skill-worthiness
    reasoning_candidates = []
    for s in state.get("completed_steps", []):
        if not s.get("skill") and s.get("status") == "completed":
            if await _should_become_skill(s, state["task_description"], llm):
                reasoning_candidates.append(s)

    if not missing_steps and not reasoning_candidates:
        return {"pending_skill_proposals": state.get("pending_skill_proposals", [])}

    # Prioritise MISSING skill gaps; fall back to reasoning patterns
    if missing_steps:
        step = missing_steps[-1]
        skill_description = step.get("description", "Unknown capability")
        context = f"Task: {state['task_description']}\nFailed step: {skill_description}"
    else:
        step = reasoning_candidates[-1]
        skill_description = step.get("description", "Unknown capability")
        context = (
            f"Task: {state['task_description']}\n"
            f"Reasoning step handled by LLM: {skill_description}\n"
            f"This was done manually — propose a reusable skill to automate it."
        )

    logger.info(f"[SKILL_PROPOSER] Proposing skill for: {skill_description[:80]}")

    thoughts = list(state.get("thoughts", []))
    thoughts.append(f"Proposing new skill: {skill_description[:80]}")

    try:
        # Generate skill code
        code_prompt = SKILL_GENERATION_PROMPT.format(
            skill_description=skill_description,
            context=context,
        )
        code = await llm.chat(
            [{"role": "user", "content": code_prompt}],
            temperature=0.3,
            max_tokens=2048,
        )
        # Strip markdown fences if present
        code = code.strip()
        if code.startswith("```"):
            lines = code.split("\n")
            code = "\n".join(lines[1:-1]) if lines[-1].strip() == "```" else "\n".join(lines[1:])

        # Get metadata
        meta_prompt = SKILL_METADATA_PROMPT.format(code=code)
        meta_raw = await llm.chat(
            [{"role": "user", "content": meta_prompt}],
            temperature=0.2,
            max_tokens=512,
        )
        try:
            start = meta_raw.find("{")
            end = meta_raw.rfind("}") + 1
            meta = json.loads(meta_raw[start:end])
        except Exception:
            meta = {
                "name": "auto_skill_" + str(hash(skill_description))[:6],
                "description": skill_description[:100],
                "tags": ["auto-generated"],
                "parameters_schema": {},
            }

        skill_data = SkillCreate(
            name=meta.get("name", "auto_skill"),
            description=meta.get("description", skill_description),
            code=code,
            tags=meta.get("tags", ["auto-generated"]),
            parameters_schema=meta.get("parameters_schema", {}),
            created_by="llm",
            proposed_by_model=state.get("active_model", "unknown"),
        )

        success, reason, skill = await registry.propose_skill(skill_data)

        proposals = list(state.get("pending_skill_proposals", []))
        if skill:
            proposals.append({"skill_id": skill.id, "name": skill.name, "status": "pending_approval"})

        thoughts.append(f"  → Skill '{skill_data.name}' proposed, awaiting approval")
        logger.info(f"[SKILL_PROPOSER] Proposed '{skill_data.name}': {reason}")

        return {
            "pending_skill_proposals": proposals,
            "thoughts": thoughts,
        }

    except Exception as e:
        logger.error(f"[SKILL_PROPOSER] Error: {e}")
        thoughts.append(f"  → Skill proposal failed: {e}")
        return {"thoughts": thoughts}
