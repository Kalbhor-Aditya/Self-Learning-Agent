import logging
from pathlib import Path

logger = logging.getLogger("skill")

ALLOWED_ROOT = Path("C:/Users/adity/OneDrive/Desktop/Agents")
OUTPUT_DIR = ALLOWED_ROOT / "output"


def _safe_path(path_str: str) -> Path | None:
    """Resolve path; relative paths go inside output/ directory."""
    p = Path(path_str)
    if not p.is_absolute():
        p = OUTPUT_DIR / p
    p = p.resolve()
    if not str(p).startswith(str(ALLOWED_ROOT.resolve())):
        return None
    return p


def run(args: dict) -> dict:
    """Read, write, append, list, or check files within the project directory."""
    operation = args.get("operation", "read")
    path_str = args.get("path", "")

    if not path_str:
        return {"success": False, "result": None, "error": "path is required"}

    safe = _safe_path(path_str)
    if safe is None:
        return {"success": False, "result": None, "error": "Path outside allowed directory"}

    try:
        if operation == "read":
            if not safe.exists():
                return {"success": False, "result": None, "error": f"File not found: {safe}"}
            content = safe.read_text(encoding="utf-8")
            logger.info(f"file_ops: read {safe} ({len(content)} chars)")
            return {"success": True, "result": content, "error": None}

        elif operation in ("write", "create"):
            content = args.get("content", "")
            safe.parent.mkdir(parents=True, exist_ok=True)
            safe.write_text(content, encoding="utf-8")
            logger.info(f"file_ops: wrote {safe} ({len(content)} chars)")
            return {"success": True, "result": f"File written: {safe}", "error": None}

        elif operation == "append":
            content = args.get("content", "")
            safe.parent.mkdir(parents=True, exist_ok=True)
            with open(safe, "a", encoding="utf-8") as f:
                f.write(content)
            logger.info(f"file_ops: appended to {safe}")
            return {"success": True, "result": f"Appended to: {safe}", "error": None}

        elif operation == "list":
            target = safe if safe.is_dir() else safe.parent
            if not target.exists():
                return {"success": True, "result": [], "error": None}
            items = [str(p.name) for p in target.iterdir()]
            return {"success": True, "result": items, "error": None}

        elif operation == "delete":
            if safe.exists():
                safe.unlink()
                return {"success": True, "result": f"Deleted: {safe}", "error": None}
            return {"success": False, "result": None, "error": "File not found"}

        elif operation == "exists":
            return {"success": True, "result": safe.exists(), "error": None}

        else:
            return {"success": False, "result": None, "error": f"Unknown operation '{operation}'. Available: read, write, create, append, list, delete, exists"}

    except Exception as e:
        logger.error(f"file_ops failed on '{safe}': {e}")
        return {"success": False, "result": None, "error": str(e)}
