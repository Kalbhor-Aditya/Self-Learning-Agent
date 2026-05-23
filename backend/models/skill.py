import uuid
from datetime import datetime
from sqlalchemy import Column, String, Integer, Float, Boolean, JSON, DateTime, Text, ForeignKey
from sqlalchemy.orm import relationship
from pydantic import BaseModel, Field, ConfigDict
from core.database import Base
from models.enums import SkillStatus


class SkillORM(Base):
    __tablename__ = "skills"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(100), unique=True, nullable=False)
    description = Column(Text)
    code = Column(Text, nullable=False)
    status = Column(String(30), default=SkillStatus.PROPOSED.value)
    version = Column(Integer, default=1)

    # Skill DNA
    confidence_score = Column(Float, default=0.0)
    usage_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    failure_count = Column(Integer, default=0)
    success_rate = Column(Float, default=0.0)

    # Lineage
    parent_skill_ids = Column(JSON, default=list)
    is_composite = Column(Boolean, default=False)
    composition_recipe = Column(JSON, nullable=True)

    # Meta
    tags = Column(JSON, default=list)
    required_imports = Column(JSON, default=list)
    parameters_schema = Column(JSON, default=dict)
    created_by = Column(String(50), default="llm")
    proposed_by_model = Column(String(100), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    approved_at = Column(DateTime, nullable=True)
    approved_by = Column(String(50), nullable=True)

    # Sandbox
    sandbox_output = Column(Text, nullable=True)
    sandbox_error = Column(Text, nullable=True)
    sandbox_duration_ms = Column(Integer, nullable=True)

    versions = relationship("SkillVersionORM", back_populates="skill", cascade="all, delete-orphan")


class SkillVersionORM(Base):
    __tablename__ = "skill_versions"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    skill_id = Column(String, ForeignKey("skills.id"))
    version = Column(Integer)
    code = Column(Text)
    change_summary = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    skill = relationship("SkillORM", back_populates="versions")


# Pydantic models
class SkillDNA(BaseModel):
    confidence_score: float = 0.0
    usage_count: int = 0
    success_count: int = 0
    failure_count: int = 0
    success_rate: float = 0.0
    parent_skill_ids: list[str] = []
    is_composite: bool = False


class SkillCreate(BaseModel):
    name: str
    description: str
    code: str
    tags: list[str] = []
    required_imports: list[str] = []
    parameters_schema: dict = {}
    created_by: str = "llm"
    proposed_by_model: str | None = None
    parent_skill_ids: list[str] = []


class SkillRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    description: str
    code: str
    status: str
    version: int
    confidence_score: float
    usage_count: int
    success_count: int
    failure_count: int
    success_rate: float
    parent_skill_ids: list
    is_composite: bool
    tags: list
    created_by: str
    proposed_by_model: str | None
    sandbox_output: str | None
    sandbox_error: str | None
    sandbox_duration_ms: int | None
    created_at: datetime
    approved_at: datetime | None
