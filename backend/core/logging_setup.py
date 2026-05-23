import logging
import logging.handlers
import json
import asyncio
from pathlib import Path
from collections import deque
from datetime import datetime


AGENT_LOGGER = "agent"
LLM_LOGGER = "llm"
SKILL_LOGGER = "skill"
MCP_LOGGER = "mcp"
API_LOGGER = "api"
MEMORY_LOGGER = "memory"


_log_ring_buffer: deque = deque(maxlen=500)
_log_subscribers: list[asyncio.Queue] = []


class RingBufferHandler(logging.Handler):
    def emit(self, record: logging.LogRecord):
        entry = {
            "ts": datetime.utcfromtimestamp(record.created).isoformat() + "Z",
            "logger": record.name,
            "level": record.levelname,
            "msg": self.format(record),
        }
        _log_ring_buffer.append(entry)
        for q in _log_subscribers:
            try:
                q.put_nowait(entry)
            except asyncio.QueueFull:
                pass


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        obj = {
            "ts": datetime.utcfromtimestamp(record.created).isoformat() + "Z",
            "logger": record.name,
            "level": record.levelname,
            "msg": record.getMessage(),
        }
        if record.exc_info:
            obj["exc"] = self.formatException(record.exc_info)
        return json.dumps(obj)


def setup_logging(log_level: str = "DEBUG", log_file: str = "logs/agent.log"):
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)

    root = logging.getLogger()
    root.setLevel(getattr(logging, log_level.upper(), logging.DEBUG))

    # Remove default handlers
    root.handlers.clear()

    # Console handler — human readable
    console = logging.StreamHandler()
    console.setLevel(logging.INFO)
    console.setFormatter(logging.Formatter(
        "%(asctime)s | %(name)-12s | %(levelname)-8s | %(message)s",
        datefmt="%H:%M:%S",
    ))
    root.addHandler(console)

    # File handler — JSON structured, rotating daily
    file_handler = logging.handlers.TimedRotatingFileHandler(
        log_file, when="midnight", backupCount=30, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(JsonFormatter())
    root.addHandler(file_handler)

    # Ring buffer handler for frontend streaming
    ring = RingBufferHandler()
    ring.setLevel(logging.DEBUG)
    ring.setFormatter(logging.Formatter("%(name)s | %(levelname)s | %(message)s"))
    root.addHandler(ring)

    # Reduce noise from libraries
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)
    logging.getLogger("uvicorn.access").setLevel(logging.WARNING)


def get_log_buffer() -> list[dict]:
    return list(_log_ring_buffer)


def subscribe_to_logs() -> asyncio.Queue:
    q: asyncio.Queue = asyncio.Queue(maxsize=200)
    _log_subscribers.append(q)
    return q


def unsubscribe_from_logs(q: asyncio.Queue):
    try:
        _log_subscribers.remove(q)
    except ValueError:
        pass
