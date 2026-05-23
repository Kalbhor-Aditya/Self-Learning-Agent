from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path


class Settings(BaseSettings):
    # Provider API keys — get free keys at the URLs below
    GROQ_API_KEY: str = ""           # console.groq.com — free, no credit card
    OPENROUTER_API_KEY: str = ""     # openrouter.ai — free models available
    HF_API_TOKEN: str = ""           # huggingface.co/settings/tokens — kept for future use

    DATABASE_URL: str = "sqlite+aiosqlite:///./agents.db"
    SANDBOX_TIMEOUT_SECONDS: int = 10
    SERVER_PORT: int = 8000
    MCP_FILESYSTEM_ROOT: str = "C:/Users/adity/OneDrive/Desktop/Agents"
    LOG_LEVEL: str = "DEBUG"
    LOG_FILE: str = "logs/agent.log"
    MAX_ITERATIONS: int = 15
    REFLECTION_ENABLED: bool = True
    DEFAULT_PERSONALITY: str = "focused"
    DEFAULT_MODEL: str = "llama3.3-70b"
    CORS_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]
    LOG_RING_BUFFER_SIZE: int = 500

    model_config = SettingsConfigDict(
        env_file=str(Path(__file__).resolve().parents[2] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
