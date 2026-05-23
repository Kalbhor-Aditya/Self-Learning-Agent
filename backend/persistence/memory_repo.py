import logging
import uuid
from datetime import datetime
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from models.memory import AgentMemoryORM, ConversationTurnORM
from models.enums import MemoryType

logger = logging.getLogger("memory")


class MemoryRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def store(self, memory_type: MemoryType, key: str, value: dict | list | str, task_id: str | None = None) -> AgentMemoryORM:
        mem = AgentMemoryORM(
            id=str(uuid.uuid4()),
            memory_type=memory_type.value,
            key=key,
            value=value,
            task_id=task_id,
        )
        self.session.add(mem)
        logger.debug(f"Stored {memory_type.value} memory: {key}")
        return mem

    async def get_by_key(self, key: str) -> AgentMemoryORM | None:
        result = await self.session.execute(
            select(AgentMemoryORM).where(AgentMemoryORM.key == key).order_by(AgentMemoryORM.created_at.desc())
        )
        mem = result.scalar_one_or_none()
        if mem:
            mem.access_count += 1
            mem.last_accessed = datetime.utcnow()
        return mem

    async def list_by_type(self, memory_type: MemoryType) -> list[AgentMemoryORM]:
        result = await self.session.execute(
            select(AgentMemoryORM)
            .where(AgentMemoryORM.memory_type == memory_type.value)
            .order_by(AgentMemoryORM.created_at.desc())
            .limit(100)
        )
        return list(result.scalars().all())

    async def clear_episodic(self):
        await self.session.execute(
            delete(AgentMemoryORM).where(AgentMemoryORM.memory_type == MemoryType.EPISODIC.value)
        )
        logger.info("Cleared episodic memory")

    async def save_turn(self, session_id: str, role: str, content: str, model_used: str | None = None):
        turn = ConversationTurnORM(
            id=str(uuid.uuid4()),
            session_id=session_id,
            role=role,
            content=content,
            model_used=model_used,
        )
        self.session.add(turn)

    async def get_recent_turns(self, session_id: str, limit: int = 20) -> list[ConversationTurnORM]:
        result = await self.session.execute(
            select(ConversationTurnORM)
            .where(ConversationTurnORM.session_id == session_id)
            .order_by(ConversationTurnORM.created_at.desc())
            .limit(limit)
        )
        turns = list(result.scalars().all())
        return list(reversed(turns))
