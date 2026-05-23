from dataclasses import dataclass, field


@dataclass
class GitServerConfig:
    name: str = "git"
    display_name: str = "Git"
    command: list = field(default_factory=lambda: ["uvx", "mcp-server-git"])
    args_template: list = field(default_factory=list)
    capabilities: list = field(default_factory=lambda: ["git_status", "git_diff", "git_log", "git_add", "git_commit"])
