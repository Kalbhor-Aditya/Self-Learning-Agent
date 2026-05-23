import logging
from fastapi import APIRouter
from core.database import get_session
from persistence.task_repo import TaskRepository
from models.task import AuditEntryRead

logger = logging.getLogger("api")
router = APIRouter(prefix="/api/audit")


@router.get("/{task_id}", response_model=list[AuditEntryRead])
async def get_audit(task_id: str):
    async with get_session() as session:
        repo = TaskRepository(session)
        entries = await repo.list_audit_for_task(task_id)
    return [AuditEntryRead.model_validate(e) for e in entries]


@router.get("")
async def list_tasks():
    async with get_session() as session:
        repo = TaskRepository(session)
        tasks = await repo.list_recent_tasks(20)
    return [
        {
            "id": t.id,
            "user_message": t.user_message[:100],
            "status": t.status,
            "model_used": t.model_used,
            "personality_mode": t.personality_mode,
            "started_at": t.started_at.isoformat() if t.started_at else None,
            "duration_ms": t.duration_ms,
        }
        for t in tasks
    ]
