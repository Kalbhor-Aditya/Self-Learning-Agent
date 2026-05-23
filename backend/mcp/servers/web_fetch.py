from dataclasses import dataclass, field


@dataclass
class WebFetchServerConfig:
    name: str = "web_fetch"
    display_name: str = "Web Fetch"
    command: list = field(default_factory=lambda: ["uvx", "mcp-server-fetch"])
    args_template: list = field(default_factory=list)
    capabilities: list = field(default_factory=lambda: ["fetch"])
