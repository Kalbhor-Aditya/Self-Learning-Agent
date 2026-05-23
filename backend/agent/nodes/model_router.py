import logging
from llm.router import AdaptiveModelRouter
from llm.client import LLMClient
from agent.state import AgentState

logger = logging.getLogger("llm")
router = AdaptiveModelRouter()


async def model_router_node(state: AgentState, llm_holder: dict) -> dict:
    task = state.get("task_description", "")
    current_model = state.get("active_model", "llama3.3-70b")

    suggested, reason = router.suggest_model(task, current_model)

    if reason:
        logger.info(f"[MODEL_ROUTER] Suggesting switch: {current_model} → {suggested} ({reason})")
        return {
            "model_switch_suggested": True,
            "suggested_model": suggested,
            "switch_reason": reason,
            "thoughts": list(state.get("thoughts", [])) + [f"Model suggestion: {suggested} ({reason})"],
        }
    return {
        "model_switch_suggested": False,
        "suggested_model": None,
        "switch_reason": None,
    }
