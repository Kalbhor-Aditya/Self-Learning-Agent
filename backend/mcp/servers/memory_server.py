from dataclasses import dataclass, field


@dataclass
class MemoryServerConfig:
    name: str = "memory"
    display_name: str = "Memory"
    command: list = field(default_factory=lambda: ["uvx", "mcp-server-memory"])
    args_template: list = field(default_factory=list)
    capabilities: list = field(default_factory=lambda: ["create_entities", "search_nodes", "open_nodes", "add_observations"])
