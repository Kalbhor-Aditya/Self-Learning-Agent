from models.enums import ModelCapability

# Provider configurations — all use OpenAI-compatible chat completions API
PROVIDERS = {
    "groq": {
        "display_name": "Groq (Free)",
        "base_url": "https://api.groq.com/openai/v1",
        "api_key_setting": "GROQ_API_KEY",
        "rate_limit_note": "30 req/min, 14,400 req/day — completely free",
        "signup_url": "https://console.groq.com",
    },
    "openrouter": {
        "display_name": "OpenRouter (Free models)",
        "base_url": "https://openrouter.ai/api/v1",
        "api_key_setting": "OPENROUTER_API_KEY",
        "rate_limit_note": "50 req/day free tier",
        "signup_url": "https://openrouter.ai",
    },
}

AVAILABLE_MODELS: dict[str, dict] = {
    # ── Groq production models ───────────────────────────────────
    "llama3.3-70b": {
        "id": "llama-3.3-70b-versatile",
        "display_name": "Llama 3.3 70B Versatile (Groq · Free)",
        "provider": "groq",
        "license": "Llama 3",
        "context_window": 131072,
        "strengths": [ModelCapability.GENERAL, ModelCapability.CODE, ModelCapability.REASONING],
        "default_temperature": 0.4,
        "free_tier": True,
    },
    "llama3.1-8b": {
        "id": "llama-3.1-8b-instant",
        "display_name": "Llama 3.1 8B Instant (Groq · Free)",
        "provider": "groq",
        "license": "Llama 3",
        "context_window": 131072,
        "strengths": [ModelCapability.GENERAL, ModelCapability.REASONING],
        "default_temperature": 0.5,
        "free_tier": True,
    },
    "qwen-qwq-32b": {
        "id": "qwen-qwq-32b",
        "display_name": "Qwen QwQ 32B (Groq · Free)",
        "provider": "groq",
        "license": "Apache 2.0",
        "context_window": 131072,
        "strengths": [ModelCapability.REASONING, ModelCapability.MATH, ModelCapability.CODE],
        "default_temperature": 0.3,
        "free_tier": True,
    },
    "gemma2-9b": {
        "id": "gemma2-9b-it",
        "display_name": "Gemma 2 9B (Groq · Free)",
        "provider": "groq",
        "license": "Apache 2.0",
        "context_window": 8192,
        "strengths": [ModelCapability.GENERAL, ModelCapability.REASONING],
        "default_temperature": 0.5,
        "free_tier": True,
    },
    # ── OpenRouter free models ───────────────────────────────────
    "deepseek-r1-free": {
        "id": "deepseek/deepseek-r1:free",
        "display_name": "DeepSeek R1 (OpenRouter · Free)",
        "provider": "openrouter",
        "license": "MIT",
        "context_window": 131072,
        "strengths": [ModelCapability.REASONING, ModelCapability.CODE, ModelCapability.MATH],
        "default_temperature": 0.3,
        "free_tier": True,
    },
    "llama3.3-70b-openrouter": {
        "id": "meta-llama/llama-3.3-70b-instruct:free",
        "display_name": "Llama 3.3 70B (OpenRouter · Free)",
        "provider": "openrouter",
        "license": "Llama 3",
        "context_window": 131072,
        "strengths": [ModelCapability.GENERAL, ModelCapability.CODE],
        "default_temperature": 0.5,
        "free_tier": True,
    },
}

TASK_TYPE_MODEL_MAP: dict[str, str] = {
    "code_generation": "qwen-qwq-32b",
    "code_review": "qwen-qwq-32b",
    "mathematical": "qwen-qwq-32b",
    "data_analysis": "llama3.3-70b",
    "reasoning": "qwen-qwq-32b",
    "general_qa": "llama3.1-8b",
    "creative": "llama3.3-70b",
    "quick_task": "llama3.1-8b",
    "classification": "llama3.1-8b",
}

DEFAULT_MODEL_KEY = "llama3.3-70b"
