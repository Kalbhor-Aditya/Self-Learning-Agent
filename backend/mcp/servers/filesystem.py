from dataclasses import dataclass, field
from core.config import settings


@dataclass
class FilesystemServerConfig:
    name: str = "filesystem"
    display_name: str = "Filesystem"
    command: list = field(default_factory=lambda: ["uvx", "mcp-server-filesystem"])
    capabilities: list = field(default_factory=lambda: ["read_file", "write_file", "list_directory", "create_directory"])

    @property
    def args(self) -> list[str]:
        return [settings.MCP_FILESYSTEM_ROOT]
