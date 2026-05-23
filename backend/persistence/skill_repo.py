import logging
import uuid
from datetime import datetime
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from models.skill import SkillORM, SkillVersionORM, SkillCreate, SkillRead
from models.enums import SkillStatus

logger = logging.getLogger("skill")


class SkillRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, data: SkillCreate) -> SkillORM:
        skill = SkillORM(
            id=str(uuid.uuid4()),
            name=data.name,
            description=data.description,
            code=data.code,
            tags=data.tags,
            required_imports=data.required_imports,
            parameters_schema=data.parameters_schema,
            created_by=data.created_by,
            proposed_by_model=data.proposed_by_model,
            parent_skill_ids=data.parent_skill_ids,
            status=SkillStatus.PROPOSED.value,
        )
        self.session.add(skill)
        await self.session.flush()
        logger.info(f"Created skill proposal: {skill.name} (id={skill.id})")
        return skill

    async def get_by_name(self, name: str) -> SkillORM | None:
        result = await self.session.execute(select(SkillORM).where(SkillORM.name == name))
        return result.scalar_one_or_none()

    async def get_by_id(self, skill_id: str) -> SkillORM | None:
        result = await self.session.execute(select(SkillORM).where(SkillORM.id == skill_id))
        return result.scalar_one_or_none()

    async def list_by_status(self, status: SkillStatus) -> list[SkillORM]:
        result = await self.session.execute(
            select(SkillORM).where(SkillORM.status == status.value).order_by(SkillORM.created_at.desc())
        )
        return list(result.scalars().all())

    async def list_approved(self) -> list[SkillORM]:
        return await self.list_by_status(SkillStatus.APPROVED)

    async def update_sandbox_result(
        self, skill_id: str, passed: bool, output: str, error: str | None, duration_ms: int
    ):
        status = SkillStatus.SANDBOX_PASSED if passed else SkillStatus.SANDBOX_FAILED
        await self.session.execute(
            update(SkillORM)
            .where(SkillORM.id == skill_id)
            .values(
                status=status.value,
                sandbox_output=output,
                sandbox_error=error,
                sandbox_duration_ms=duration_ms,
            )
        )
        logger.info(f"Sandbox result for {skill_id}: {'PASSED' if passed else 'FAILED'} ({duration_ms}ms)")

    async def approve(self, skill_id: str, approved_by: str = "human") -> SkillORM | None:
        skill = await self.get_by_id(skill_id)
        if not skill:
            return None
        skill.status = SkillStatus.APPROVED.value
        skill.approved_at = datetime.utcnow()
        skill.approved_by = approved_by
        # Save version snapshot
        version = SkillVersionORM(
            skill_id=skill.id,
            version=skill.version,
            code=skill.code,
            change_summary="Initial approval",
        )
        self.session.add(version)
        logger.info(f"Skill approved: {skill.name} by {approved_by}")
        return skill

    async def reject(self, skill_id: str) -> SkillORM | None:
        skill = await self.get_by_id(skill_id)
        if not skill:
            return None
        skill.status = SkillStatus.REJECTED.value
        logger.info(f"Skill rejected: {skill.name}")
        return skill

    async def update_dna(self, skill_name: str, success: bool):
        skill = await self.get_by_name(skill_name)
        if not skill:
            return
        skill.usage_count += 1
        if success:
            skill.success_count += 1
        else:
            skill.failure_count += 1
        if skill.usage_count > 0:
            skill.success_rate = skill.success_count / skill.usage_count
        failure_rate = skill.failure_count / max(skill.usage_count, 1)
        skill.confidence_score = (
            0.4 * skill.success_rate
            + 0.3 * min(skill.usage_count / 100.0, 1.0)
            + 0.3 * (1.0 - failure_rate)
        )
        logger.debug(f"DNA updated for {skill_name}: confidence={skill.confidence_score:.2f}")
