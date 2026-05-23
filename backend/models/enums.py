from enum import Enum


class SkillStatus(str, Enum):
    PROPOSED = "proposed"
    SANDBOX_PENDING = "sandbox_pending"
    SANDBOX_PASSED = "sandbox_passed"
    SANDBOX_FAILED = "sandbox_failed"
    APPROVED = "approved"
    REJECTED = "rejected"
    DEPRECATED = "deprecated"


class TaskStatus(str, Enum):
    QUEUED = "queued"
    PLANNING = "planning"
    EXECUTING = "executing"
    REFLECTING = "reflecting"
    COMPLETED = "completed"
    FAILED = "failed"


class PersonalityMode(str, Enum):
    FOCUSED = "focused"
    CREATIVE = "creative"
    ANALYTICAL = "analytical"


class ModelCapability(str, Enum):
    CODE = "code"
    REASONING = "reasoning"
    GENERAL = "general"
    MATH = "math"
    CREATIVE_WRITING = "creative_writing"


class MemoryType(str, Enum):
    EPISODIC = "episodic"
    SEMANTIC = "semantic"
    PROCEDURAL = "procedural"
