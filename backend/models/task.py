import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, JSON, DateTime, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from pydantic import BaseModel, ConfigDict
from core.database import Base


class TaskLogORM(Base):
    __tablename__ = "task_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    session_id = Column(String(100))
    user_message = Column(Text)
    status = Column(String(30), default="queued")
    personality_mode = Column(String(30), default="focused")
    model_used = Column(String(100), nullable=True)
    total_steps = Column(Integer, default=0)
    completed_steps = Column(Integer, default=0)
    result_summary = Column(Text, nullable=True)
    reflection_output = Column(Text, nullable=True)
    skills_used = Column(JSON, default=list)
    mcp_servers_used = Column(JSON, default=list)
    started_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    duration_ms = Column(Integer, nullable=True)

    steps = relationship("TaskStepORM", back_populates="task", cascade="all, delete-orphan")
    audit_entries = relationship("AuditEntryORM", back_populates="task", cascade="all, delete-orphan")


class TaskStepORM(Base):
    __tablename__ = "task_steps"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id = Column(String, ForeignKey("task_logs.id"))
    step_index = Column(Integer)
    step_description = Column(Text)
    skill_used = Column(String(100), nullable=True)
    mcp_tool_used = Column(String(100), nullable=True)
    input_data = Column(JSON, default=dict)
    output_data = Column(JSON, nullable=True)
    status = Column(String(30), default="pending")
    error_message = Column(Text, nullable=True)
    duration_ms = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    task = relationship("TaskLogORM", back_populates="steps")


class AuditEntryORM(Base):
    __tablename__ = "audit_entries"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    task_id = Column(String, ForeignKey("task_logs.id"))
    step_id = Column(String, nullable=True)
    event_type = Column(String(50))
    reasoning = Column(Text, nullable=True)
    data = Column(JSON, default=dict)
    model_at_time = Column(String(100), nullable=True)
    timestamp = Column(DateTime, default=datetime.utcnow)

    task = relationship("TaskLogORM", back_populates="audit_entries")


class AuditEntryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    task_id: str
    event_type: str
    reasoning: str | None
    data: dict
    model_at_time: str | None
    timestamp: datetime
