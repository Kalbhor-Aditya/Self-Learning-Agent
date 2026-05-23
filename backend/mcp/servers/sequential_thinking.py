from dataclasses import dataclass, field


@dataclass
class SequentialThinkingServerConfig:
    name: str = "sequential_thinking"
    display_name: str = "Sequential Thinking"
    command: list = field(default_factory=lambda: ["uvx", "mcp-server-sequential-thinking"])
    args_template: list = field(default_factory=list)
    capabilities: list = field(default_factory=lambda: ["sequentialthinking"])
