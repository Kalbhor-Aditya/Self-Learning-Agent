import logging
import importlib.util
import sys
from pathlib import Path
from typing import Callable
from core.database import get_session
from persistence.skill_repo import SkillRepository
from models.enums import SkillStatus
from core.exceptions import SkillNotFoundError, SkillExecutionError

logger = logging.getLogger("skill")

BASE_SKILLS_DIR = Path(__file__).parent / "base"

# Cache of loaded skill run() callables
_skill_cache: dict[str, Callable] = {}


class SkillExecutor:
    def __init__(self):
        self._load_base_skills()

    def _load_base_skills(self):
        for skill_file in BASE_SKILLS_DIR.glob("*.py"):
            if skill_file.stem == "__init__":
                continue
            skill_name = skill_file.stem
            try:
                spec = importlib.util.spec_from_file_location(skill_name, skill_file)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                if hasattr(module, "run") and callable(module.run):
                    _skill_cache[skill_name] = module.run
                    logger.debug(f"Loaded base skill: {skill_name}")
            except Exception as e:
                logger.error(f"Failed to load base skill {skill_name}: {e}")

        logger.info(f"Base skills loaded: {list(_skill_cache.keys())}")

    def load_from_code(self, skill_name: str, code: str):
        namespace: dict = {}
        try:
            exec(compile(code, skill_name, "exec"), namespace)
            if "run" in namespace and callable(namespace["run"]):
                _skill_cache[skill_name] = namespace["run"]
                logger.info(f"Dynamically loaded skill: {skill_name}")
            else:
                raise ValueError("No callable run() found in skill code")
        except Exception as e:
            logger.error(f"Failed to load dynamic skill {skill_name}: {e}")
            raise

    async def load_approved_from_db(self):
        async with get_session() as session:
            repo = SkillRepository(session)
            skills = await repo.list_approved()
            for skill in skills:
                if skill.name not in _skill_cache:
                    try:
                        self.load_from_code(skill.name, skill.code)
                    except Exception as e:
                        logger.error(f"Could not load DB skill {skill.name}: {e}")

    def get_available_skills(self) -> list[str]:
        return list(_skill_cache.keys())

    async def execute(self, skill_name: str, args: dict) -> dict:
        if skill_name not in _skill_cache:
            # Try loading from DB
            async with get_session() as session:
                repo = SkillRepository(session)
                skill = await repo.get_by_name(skill_name)
                if skill and skill.status == SkillStatus.APPROVED.value:
                    self.load_from_code(skill_name, skill.code)
                else:
                    raise SkillNotFoundError(f"Skill '{skill_name}' not found or not approved")

        run_fn = _skill_cache[skill_name]
        logger.info(f"Executing skill: {skill_name} with args={list(args.keys())}")
        try:
            result = run_fn(args)
            success = result.get("success", False)
            # Update DNA
            async with get_session() as session:
                repo = SkillRepository(session)
                await repo.update_dna(skill_name, success)
            return result
        except Exception as e:
            logger.error(f"Skill '{skill_name}' execution error: {e}")
            async with get_session() as session:
                repo = SkillRepository(session)
                await repo.update_dna(skill_name, False)
            raise SkillExecutionError(str(e))
