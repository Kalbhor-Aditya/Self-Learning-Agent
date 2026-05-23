import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, JSON, DateTime, Text, ForeignKey
from pydantic import BaseModel, ConfigDict
from core.database import Base
from models.enums import MemoryType


class AgentMemoryORM(Base):
    __tablename__ = "agent_memory"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    memory_type = Column(String(30), default=MemoryType.EPISODIC.value)
    key = Column(String(200))
    value = Column(JSON)
    relevance_score = Column(Float, default=1.0)
    access_count = Column(Integer, default=0)
    last_accessed = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    task_id = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class ConversationTurnORM(Base):
    __tablename__ = "conversation_turns"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(100))
    role = Column(String(20))
    content = Column(Text)
    model_used = Column(String(100), nullable=True)
    tokens_used = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class MemoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    memory_type: str
    key: str
    value: dict | list | str | None
    relevance_score: float
    access_count: int
    created_at: datetime
