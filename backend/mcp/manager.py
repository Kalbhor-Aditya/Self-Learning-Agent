import asyncio
import logging
import subprocess
from datetime import datetime
from core.database import get_session
from models.mcp_server import MCPServerConfigORM
from sqlalchemy import select, update

logger = logging.getLogger("mcp")

MCP_SERVER_DEFAULTS = [
    {"name": "web_fetch", "display_name": "Web Fetch", "server_type": "web_fetch", "capabilities": ["fetch"]},
    {"name": "git", "display_name": "Git", "server_type": "git", "capabilities": ["git_status", "git_diff", "git_log"]},
    {"name": "memory", "display_name": "Memory", "server_type": "memory", "capabilities": ["create_entities", "search_nodes"]},
    {"name": "sequential_thinking", "display_name": "Sequential Thinking", "server_type": "sequential_thinking", "capabilities": ["sequentialthinking"]},
    {"name": "filesystem", "display_name": "Filesystem", "server_type": "filesystem", "capabilities": ["read_file", "write_file", "list_directory"]},
]

MCP_COMMANDS = {
    "web_fetch": ["uvx", "mcp-server-fetch"],
    "git": ["uvx", "mcp-server-git"],
    "memory": ["uvx", "mcp-server-memory"],
    "sequential_thinking": ["uvx", "mcp-server-sequential-thinking"],
    "filesystem": ["uvx", "mcp-server-filesystem", "."],
}


class MCPManager:
    def __init__(self):
        self._processes: dict[str, subprocess.Popen] = {}

    async def init_defaults(self):
        async with get_session() as session:
            for default in MCP_SERVER_DEFAULTS:
                result = await session.execute(
                    select(MCPServerConfigORM).where(MCPServerConfigORM.name == default["name"])
                )
                existing = result.scalar_one_or_none()
                if not existing:
                    server = MCPServerConfigORM(**default)
                    session.add(server)
            logger.info("MCP server defaults initialized")

    async def list_servers(self) -> list[MCPServerConfigORM]:
        async with get_session() as session:
            result = await session.execute(select(MCPServerConfigORM))
            return list(result.scalars().all())

    async def enable_server(self, server_name: str) -> bool:
        logger.info(f"[MCP] Enabling server: {server_name}")
        cmd = MCP_COMMANDS.get(server_name)
        if not cmd:
            logger.error(f"[MCP] No command for server: {server_name}")
            return False
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            self._processes[server_name] = proc
            await self._update_status(server_name, True, "healthy")
            logger.info(f"[MCP] Server '{server_name}' started (pid={proc.pid})")
            return True
        except FileNotFoundError:
            logger.warning(f"[MCP] uvx not found — server '{server_name}' unavailable")
            await self._update_status(server_name, False, "error", "uvx not installed")
            return False
        except Exception as e:
            logger.error(f"[MCP] Failed to start '{server_name}': {e}")
            await self._update_status(server_name, False, "error", str(e))
            return False

    async def disable_server(self, server_name: str) -> bool:
        logger.info(f"[MCP] Disabling server: {server_name}")
        proc = self._processes.pop(server_name, None)
        if proc:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        await self._update_status(server_name, False, "stopped")
        return True

    async def _update_status(self, name: str, is_enabled: bool, health: str, error: str | None = None):
        async with get_session() as session:
            await session.execute(
                update(MCPServerConfigORM)
                .where(MCPServerConfigORM.name == name)
                .values(
                    is_enabled=is_enabled,
                    health_status=health,
                    error_message=error,
                    last_health_check=datetime.utcnow(),
                )
            )

    def get_enabled_servers(self) -> list[str]:
        return list(self._processes.keys())

    async def shutdown_all(self):
        for name in list(self._processes.keys()):
            await self.disable_server(name)
        logger.info("[MCP] All servers shut down")
