import asyncio
import logging
from typing import AsyncGenerator
from openai import OpenAI, AsyncOpenAI
from llm.models import AVAILABLE_MODELS, PROVIDERS, DEFAULT_MODEL_KEY
from core.config import settings

logger = logging.getLogger("llm")


def _get_api_key(provider: str) -> str:
    key_map = {
        "groq": settings.GROQ_API_KEY,
        "openrouter": settings.OPENROUTER_API_KEY,
    }
    key = key_map.get(provider, "")
    if not key:
        raise ValueError(
            f"No API key set for provider '{provider}'. "
            f"Add {PROVIDERS[provider]['api_key_setting']}=<your_key> to .env\n"
            f"Get a free key at: {PROVIDERS[provider]['signup_url']}"
        )
    return key


class LLMClient:
    def __init__(self, model_key: str = DEFAULT_MODEL_KEY):
        if model_key not in AVAILABLE_MODELS:
            logger.warning(f"Unknown model key '{model_key}', falling back to {DEFAULT_MODEL_KEY}")
            model_key = DEFAULT_MODEL_KEY

        self.model_key = model_key
        self.model_config = AVAILABLE_MODELS[model_key]
        self.provider = self.model_config["provider"]
        provider_cfg = PROVIDERS[self.provider]

        api_key = _get_api_key(self.provider)

        extra_headers = {}
        if self.provider == "openrouter":
            extra_headers = {
                "HTTP-Referer": "http://localhost:5173",
                "X-Title": "AgentOS",
            }

        # Sync client for non-streaming calls
        self._client = OpenAI(
            api_key=api_key,
            base_url=provider_cfg["base_url"],
            default_headers=extra_headers,
        )
        # Async client for streaming — never blocks the event loop
        self._async_client = AsyncOpenAI(
            api_key=api_key,
            base_url=provider_cfg["base_url"],
            default_headers=extra_headers,
        )

        logger.info(
            f"LLMClient initialized: {self.model_config['display_name']} "
            f"via {provider_cfg['display_name']}"
        )

    def switch_model(self, new_model_key: str) -> "LLMClient":
        logger.info(f"Switching model: {self.model_key} → {new_model_key}")
        return LLMClient(new_model_key)

    async def chat(
        self,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int = 4096,
    ) -> str:
        temp = temperature if temperature is not None else self.model_config["default_temperature"]
        model_id = self.model_config["id"]
        logger.debug(f"[REQUEST] model={model_id} msgs={len(messages)} temp={temp}")

        try:
            response = self._client.chat.completions.create(
                model=model_id,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temp,
                stream=False,
            )
            content = response.choices[0].message.content or ""
            tokens_out = response.usage.completion_tokens if response.usage else 0
            logger.debug(f"[RESPONSE] model={model_id} tokens_out={tokens_out}")
            return content
        except Exception as e:
            logger.error(f"[ERROR] model={model_id} provider={self.provider} error={e}")
            raise

    async def stream_chat(
        self,
        messages: list[dict],
        temperature: float | None = None,
        max_tokens: int = 4096,
    ) -> AsyncGenerator[str, None]:
        """Truly async streaming — each chunk yielded without blocking the event loop."""
        temp = temperature if temperature is not None else self.model_config["default_temperature"]
        model_id = self.model_config["id"]
        logger.debug(f"[STREAM_REQUEST] model={model_id}")

        try:
            stream = await self._async_client.chat.completions.create(
                model=model_id,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temp,
                stream=True,
            )
            token_count = 0
            async for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    token_count += 1
                    yield delta
                    # Yield to event loop so the WebSocket send task can run between tokens
                    await asyncio.sleep(0)
            logger.debug(f"[STREAM_DONE] model={model_id} chunks={token_count}")
        except Exception as e:
            logger.error(f"[STREAM_ERROR] model={model_id} error={e}")
            raise


# Keep backward-compatible alias
HuggingFaceClient = LLMClient
