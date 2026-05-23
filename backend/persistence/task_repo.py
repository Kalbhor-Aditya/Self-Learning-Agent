import logging
import uuid
from datetime import datetime
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from models.task import TaskLogORM, TaskStepORM, AuditEntryORM

logger = logging.getLogger("agent")


class TaskRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_task(self, session_id: str, user_message: str, personality_mode: str, model_used: str) -> TaskLogORM:
        task = TaskLogORM(
            id=str(uuid.uuid4()),
            session_id=session_id,
            user_message=user_message,
            personality_mode=personality_mode,
            model_used=model_used,
            status="planning",
        )
        self.session.add(task)
        await self.session.flush()
        logger.info(f"Task created: {task.id} | {user_message[:60]}")
        return task

    async def update_status(self, task_id: str, status: str, result_summary: str | None = None):
        task = await self.get_by_id(task_id)
        if not task:
            return
        task.status = status
        if result_summary:
            task.result_summary = result_summary
        if status in ("completed", "failed"):
            task.completed_at = datetime.utcnow()
            if task.started_at:
                delta = task.completed_at - task.started_at
                task.duration_ms = int(delta.total_seconds() * 1000)
        logger.info(f"Task {task_id} → {status}")

    async def get_by_id(self, task_id: str) -> TaskLogORM | None:
        result = await self.session.execute(select(TaskLogORM).where(TaskLogORM.id == task_id))
        return result.scalar_one_or_none()

    async def add_step(self, task_id: str, step_index: int, description: str) -> TaskStepORM:
        step = TaskStepORM(
            id=str(uuid.uuid4()),
            task_id=task_id,
            step_index=step_index,
            step_description=description,
            status="pending",
        )
        self.session.add(step)
        await self.session.flush()
        return step

    async def complete_step(self, step_id: str, output: dict, skill_used: str | None = None, error: str | None = None):
        result = await self.session.execute(select(TaskStepORM).where(TaskStepORM.id == step_id))
        step = result.scalar_one_or_none()
        if not step:
            return
        step.output_data = output
        step.skill_used = skill_used
        step.error_message = error
        step.status = "failed" if error else "completed"

    async def add_audit_entry(self, task_id: str, event_type: str, reasoning: str, data: dict, model_at_time: str | None = None):
        entry = AuditEntryORM(
            id=str(uuid.uuid4()),
            task_id=task_id,
            event_type=event_type,
            reasoning=reasoning,
            data=data,
            model_at_time=model_at_time,
        )
        self.session.add(entry)
        logger.debug(f"Audit [{event_type}]: {reasoning[:80]}")

    async def list_audit_for_task(self, task_id: str) -> list[AuditEntryORM]:
        result = await self.session.execute(
            select(AuditEntryORM)
            .where(AuditEntryORM.task_id == task_id)
            .order_by(AuditEntryORM.timestamp)
        )
        return list(result.scalars().all())

    async def list_recent_tasks(self, limit: int = 20) -> list[TaskLogORM]:
        result = await self.session.execute(
            select(TaskLogORM).order_by(TaskLogORM.started_at.desc()).limit(limit)
        )
        return list(result.scalars().all())
