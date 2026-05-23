import asyncio
import inspect
import logging
from fastapi import APIRouter, HTTPException
from core.database import get_session
from persistence.skill_repo import SkillRepository
from models.skill import SkillRead
from models.enums import SkillStatus
from skills.registry import SkillRegistry, skill_approval_queue
from skills.executor import _skill_cache, BASE_SKILLS_DIR

logger = logging.getLogger("api")
router = APIRouter(prefix="/api/skills")

# Descriptions and parameter summaries for built-in skills (static, code-level)
_BUILTIN_META: dict[str, dict] = {
    "web_search":      {"description": "Search the web using DuckDuckGo and return top results.",
                        "args": "query: str, max_results: int=5",
                        "tags": ["web", "search", "internet"]},
    "file_ops":        {"description": "Read, write, append, list, or check files within the project directory.",
                        "args": "operation: read|write|create|append|delete|list|exists, path: str, content: str",
                        "tags": ["files", "filesystem", "storage"]},
    "code_execution":  {"description": "Execute or verify Python code in a sandboxed environment.",
                        "args": "operation: run|verify|syntax_check, code: str, language: str",
                        "tags": ["code", "execution", "python"]},
    "http_request":    {"description": "Make an HTTP GET or POST request to any URL.",
                        "args": "url: str, method: GET|POST, headers: dict, body: dict",
                        "tags": ["http", "api", "network"]},
    "text_processing": {"description": "Process text: summarize, extract URLs/emails, format, or transform.",
                        "args": "operation: summarize|word_count|extract_urls|…, text: str",
                        "tags": ["text", "nlp", "transform"]},
    "memory_ops":      {"description": "Store or retrieve agent memory by key across tasks.",
                        "args": "operation: store|retrieve|list|delete, key: str, value: str",
                        "tags": ["memory", "storage", "persistence"]},
}

_registry: SkillRegistry | None = None


def set_registry(r: SkillRegistry):
    global _registry
    _registry = r


@router.get("/builtins")
async def list_builtin_skills():
    """Return metadata for all pre-built base skills (always active, never in DB)."""
    result = []
    for name in sorted(_skill_cache.keys()):
        meta = _BUILTIN_META.get(name, {})
        # Fallback: read docstring from the cached function
        fn = _skill_cache[name]
        description = meta.get("description") or (inspect.getdoc(fn) or "").split("\n")[0]
        result.append({
            "name": name,
            "description": description,
            "args": meta.get("args", "args: dict"),
            "tags": meta.get("tags", ["built-in"]),
            "is_builtin": True,
        })
    return result


@router.get("", response_model=list[SkillRead])
async def list_skills(status: str | None = None):
    async with get_session() as session:
        repo = SkillRepository(session)
        if status:
            try:
                s = SkillStatus(status)
            except ValueError:
                raise HTTPException(400, f"Invalid status: {status}")
            skills = await repo.list_by_status(s)
        else:
            skills = await repo.list_approved()
    return [SkillRead.model_validate(s) for s in skills]


@router.get("/pending", response_model=list[SkillRead])
async def list_pending():
    async with get_session() as session:
        repo = SkillRepository(session)
        sandbox_passed = await repo.list_by_status(SkillStatus.SANDBOX_PASSED)
        proposed = await repo.list_by_status(SkillStatus.PROPOSED)
        all_pending = sandbox_passed + proposed
    return [SkillRead.model_validate(s) for s in all_pending]


@router.post("/{skill_id}/approve")
async def approve_skill(skill_id: str):
    if not _registry:
        raise HTTPException(500, "Registry not initialized")
    skill = await _registry.approve_skill(skill_id)
    if not skill:
        raise HTTPException(404, "Skill not found")
    logger.info(f"Skill approved via API: {skill_id}")
    return {"status": "approved", "skill_id": skill_id, "name": skill.name}


@router.post("/{skill_id}/reject")
async def reject_skill(skill_id: str):
    if not _registry:
        raise HTTPException(500, "Registry not initialized")
    skill = await _registry.reject_skill(skill_id)
    if not skill:
        raise HTTPException(404, "Skill not found")
    logger.info(f"Skill rejected via API: {skill_id}")
    return {"status": "rejected", "skill_id": skill_id}


@router.get("/queue/poll")
async def poll_approval_queue():
    """Non-blocking poll for next skill awaiting approval."""
    try:
        item = skill_approval_queue.get_nowait()
        return {"has_item": True, "skill": item}
    except asyncio.QueueEmpty:
        return {"has_item": False, "skill": None}
