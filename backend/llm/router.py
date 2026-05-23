import logging
from llm.models import AVAILABLE_MODELS, TASK_TYPE_MODEL_MAP, DEFAULT_MODEL_KEY

logger = logging.getLogger("llm")

TASK_KEYWORDS: dict[str, list[str]] = {
    "code_generation": ["write code", "implement", "function", "class", "script", "program", "python", "javascript", "debug", "fix bug"],
    "mathematical": ["calculate", "compute", "math", "equation", "formula", "solve", "probability", "statistics"],
    "data_analysis": ["analyze data", "csv", "dataset", "dataframe", "chart", "graph", "trend", "pattern"],
    "creative": ["write a story", "poem", "creative", "imagine", "invent", "design", "brainstorm"],
    "quick_task": ["what is", "define", "translate", "convert", "list", "summarize briefly"],
    "reasoning": ["explain why", "reason", "think through", "step by step", "analyze", "evaluate", "compare"],
}


class AdaptiveModelRouter:
    def detect_task_type(self, task_description: str) -> str:
        lower = task_description.lower()
        scores: dict[str, int] = {}
        for task_type, keywords in TASK_KEYWORDS.items():
            scores[task_type] = sum(1 for kw in keywords if kw in lower)
        best = max(scores, key=lambda k: scores[k])
        if scores[best] == 0:
            return "general_qa"
        return best

    def suggest_model(self, task_description: str, current_model_key: str) -> tuple[str, str | None]:
        task_type = self.detect_task_type(task_description)
        suggested = TASK_TYPE_MODEL_MAP.get(task_type, DEFAULT_MODEL_KEY)
        if suggested == current_model_key:
            return current_model_key, None
        reason = f"Task type '{task_type}' is better handled by {AVAILABLE_MODELS[suggested]['display_name']}"
        logger.info(f"Model suggestion: {current_model_key} → {suggested} ({reason})")
        return suggested, reason

    def get_temperature(self, personality: str, base_temp: float) -> float:
        multipliers = {"focused": 0.5, "creative": 1.8, "analytical": 0.7}
        mult = multipliers.get(personality, 1.0)
        return min(base_temp * mult, 1.0)
