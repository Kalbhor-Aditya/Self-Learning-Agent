import asyncio
import logging
from core.database import get_session
from models.skill import SkillCreate, SkillORM
from models.enums import SkillStatus
from persistence.skill_repo import SkillRepository
from skills.validator import SkillValidator
from skills.sandbox import SkillSandbox

logger = logging.getLogger("skill")

# Global queue: skill proposals waiting for human approval
skill_approval_queue: asyncio.Queue = asyncio.Queue()


class SkillRegistry:
    def __init__(self):
        self.validator = SkillValidator()
        self.sandbox = SkillSandbox()

    async def propose_skill(self, data: SkillCreate) -> tuple[bool, str, SkillORM | None]:
        """Full pipeline: validate → sandbox → queue for approval."""
        # 1. AST validation
        valid, reason = self.validator.validate(data.code)
        if not valid:
            logger.warning(f"Skill '{data.name}' failed validation: {reason}")
            return False, reason, None

        async with get_session() as session:
            repo = SkillRepository(session)

            # Check for duplicate name
            existing = await repo.get_by_name(data.name)
            if existing and existing.status == SkillStatus.APPROVED.value:
                logger.info(f"Skill '{data.name}' already exists and approved")
                return True, "Already approved", existing

            # 2. Create in DB
            skill = await repo.create(data)
            skill_id = skill.id
            skill_name = skill.name

        # 3. Run sandbox (outside DB session to avoid blocking)
        sandbox_result = self.sandbox.test(data.code)

        async with get_session() as session:
            repo = SkillRepository(session)
            await repo.update_sandbox_result(
                skill_id,
                sandbox_result.passed,
                sandbox_result.output,
                sandbox_result.error,
                sandbox_result.duration_ms,
            )
            skill = await repo.get_by_id(skill_id)

            if not sandbox_result.passed:
                logger.warning(f"Skill '{skill_name}' failed sandbox: {sandbox_result.error}")
                return False, f"Sandbox failed: {sandbox_result.error}", skill

            # 4. Queue for UI approval
            await skill_approval_queue.put({
                "id": skill.id,
                "name": skill.name,
                "description": skill.description,
                "code": skill.code,
                "tags": skill.tags,
                "sandbox_output": skill.sandbox_output,
                "proposed_by_model": skill.proposed_by_model,
                "confidence_score": skill.confidence_score,
            })
            logger.info(f"Skill '{skill_name}' queued for human approval")
            return True, "Queued for approval", skill

    async def get_approved_skill_names(self) -> list[str]:
        async with get_session() as session:
            repo = SkillRepository(session)
            skills = await repo.list_approved()
            return [s.name for s in skills]

    async def approve_skill(self, skill_id: str) -> SkillORM | None:
        async with get_session() as session:
            repo = SkillRepository(session)
            return await repo.approve(skill_id)

    async def reject_skill(self, skill_id: str) -> SkillORM | None:
        async with get_session() as session:
            repo = SkillRepository(session)
            return await repo.reject(skill_id)
