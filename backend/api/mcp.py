import logging
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from mcp.manager import MCPManager
from models.mcp_server import MCPServerRead

logger = logging.getLogger("api")
router = APIRouter(prefix="/api/mcp")

_mcp_manager: MCPManager | None = None


def set_mcp_manager(m: MCPManager):
    global _mcp_manager
    _mcp_manager = m


class ToggleRequest(BaseModel):
    enabled: bool


@router.get("", response_model=list[MCPServerRead])
async def list_servers():
    if not _mcp_manager:
        raise HTTPException(500, "MCP manager not initialized")
    servers = await _mcp_manager.list_servers()
    return [MCPServerRead.model_validate(s) for s in servers]


@router.post("/{server_name}/toggle")
async def toggle_server(server_name: str, body: ToggleRequest):
    if not _mcp_manager:
        raise HTTPException(500, "MCP manager not initialized")
    if body.enabled:
        success = await _mcp_manager.enable_server(server_name)
        return {"server": server_name, "status": "enabled" if success else "error"}
    else:
        await _mcp_manager.disable_server(server_name)
        return {"server": server_name, "status": "disabled"}
