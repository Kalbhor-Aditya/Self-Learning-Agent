import logging
import json
from pathlib import Path

logger = logging.getLogger("skill")

_MEMORY_FILE = Path("C:/Users/adity/OneDrive/Desktop/Agents/data/agent_memory.json")


def _load() -> dict:
    if _MEMORY_FILE.exists():
        try:
            return json.loads(_MEMORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save(data: dict):
    _MEMORY_FILE.parent.mkdir(parents=True, exist_ok=True)
    _MEMORY_FILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def run(args: dict) -> dict:
    """Store or retrieve agent memory by key."""
    operation = args.get("operation", "get")
    key = args.get("key", "")

    if not key:
        return {"success": False, "result": None, "error": "key is required"}

    try:
        if operation == "get":
            data = _load()
            value = data.get(key)
            logger.debug(f"memory_ops: get '{key}' → {'found' if value else 'not found'}")
            return {"success": True, "result": value, "error": None}

        elif operation == "set":
            value = args.get("value")
            if value is None:
                return {"success": False, "result": None, "error": "value is required for set"}
            data = _load()
            data[key] = value
            _save(data)
            logger.info(f"memory_ops: set '{key}'")
            return {"success": True, "result": f"Stored '{key}'", "error": None}

        elif operation == "delete":
            data = _load()
            removed = data.pop(key, None)
            _save(data)
            return {"success": True, "result": f"Deleted '{key}'" if removed else f"Key '{key}' not found", "error": None}

        elif operation == "list":
            data = _load()
            return {"success": True, "result": list(data.keys()), "error": None}

        else:
            return {"success": False, "result": None, "error": f"Unknown operation: {operation}"}

    except Exception as e:
        logger.error(f"memory_ops failed: {e}")
        return {"success": False, "result": None, "error": str(e)}
