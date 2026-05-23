import asyncio
import logging
import sys
import os

# Add backend dir to path so imports work
sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from contextlib import asynccontextmanager

from core.config import settings
from core.database import init_db
from core.logging_setup import setup_logging

from agent.graph import AgentGraph
from mcp.manager import MCPManager
from skills.registry import SkillRegistry

from api.websocket import router as ws_router, set_agent_graph
from api.skills import router as skills_router, set_registry
from api.mcp import router as mcp_router, set_mcp_manager
from api.audit import router as audit_router
from api.logs import router as logs_router

# Initialize logging immediately
setup_logging(settings.LOG_LEVEL, settings.LOG_FILE)
logger = logging.getLogger("api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("=" * 60)
    logger.info("Autonomous AI Agent System starting up...")
    logger.info("=" * 60)

    # Init database
    await init_db()
    logger.info("Database initialized")

    # Init MCP manager
    mcp_manager = MCPManager()
    await mcp_manager.init_defaults()
    set_mcp_manager(mcp_manager)
    logger.info("MCP manager ready")

    # Init skill registry
    registry = SkillRegistry()
    set_registry(registry)
    logger.info("Skill registry ready")

    # Init agent graph
    agent_graph = AgentGraph()
    set_agent_graph(agent_graph)
    logger.info("Agent graph ready")

    # ── Log all available tools on startup ──────────────────────
    from llm.models import AVAILABLE_MODELS, DEFAULT_MODEL_KEY
    from mcp.manager import MCP_SERVER_DEFAULTS

    skills = agent_graph.skill_executor.get_available_skills()
    logger.info(f"[TOOLS] ═══ Available Skills ({len(skills)}) ═══")
    for name in sorted(skills):
        logger.info(f"[TOOLS]   skill::{name}")

    mcp_servers = MCP_SERVER_DEFAULTS
    logger.info(f"[TOOLS] ═══ MCP Servers ({len(mcp_servers)}) ═══")
    for srv in mcp_servers:
        caps = ", ".join(srv.get("capabilities", []))
        logger.info(f"[TOOLS]   mcp::{srv['name']}  [{caps}]")

    logger.info(f"[TOOLS] ═══ LLM Models ({len(AVAILABLE_MODELS)}) ═══")
    for key, cfg in AVAILABLE_MODELS.items():
        marker = " ← default" if key == DEFAULT_MODEL_KEY else ""
        logger.info(f"[TOOLS]   model::{key}  ({cfg['display_name']}){marker}")

    logger.info(f"[TOOLS] Total tools visible: {len(skills)} skills + {len(mcp_servers)} MCP servers")
    logger.info("System ready — waiting for connections")

    yield

    # Shutdown
    logger.info("Shutting down...")
    await mcp_manager.shutdown_all()
    logger.info("Shutdown complete")


app = FastAPI(
    title="Autonomous AI Agent",
    description="Self-learning agent with skill discovery and approval workflow",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ws_router)
app.include_router(skills_router)
app.include_router(mcp_router)
app.include_router(audit_router)
app.include_router(logs_router)


@app.get("/api/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


@app.get("/api/models")
async def list_models():
    from llm.models import AVAILABLE_MODELS
    return [
        {
            "key": k,
            "display_name": v["display_name"],
            "license": v["license"],
            "strengths": [s.value for s in v["strengths"]],
        }
        for k, v in AVAILABLE_MODELS.items()
    ]


_ALLOWED_DOWNLOAD_ROOT = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "output")
)


@app.get("/api/files/download")
async def download_file(path: str):
    """Serve files created by the agent (restricted to output/ directory)."""
    abs_path = os.path.abspath(path)
    # Also allow paths already pointing inside the output dir
    if not abs_path.startswith(_ALLOWED_DOWNLOAD_ROOT) and not os.path.abspath(
        os.path.join(_ALLOWED_DOWNLOAD_ROOT, path)
    ).startswith(_ALLOWED_DOWNLOAD_ROOT):
        raise HTTPException(403, "Access denied: path outside allowed directory")
    # If relative, resolve inside output/
    if not os.path.isabs(path):
        abs_path = os.path.join(_ALLOWED_DOWNLOAD_ROOT, path)
    if not os.path.exists(abs_path) or not os.path.isfile(abs_path):
        raise HTTPException(404, f"File not found: {path}")
    return FileResponse(
        abs_path,
        filename=os.path.basename(abs_path),
        media_type="application/octet-stream",
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.SERVER_PORT,
        reload=False,
        log_level="warning",
    )
