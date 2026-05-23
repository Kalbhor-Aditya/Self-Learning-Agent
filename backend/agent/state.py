from typing import TypedDict, Annotated, Sequence
from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class Step(TypedDict):
    step_index: int
    description: str
    skill: str | None
    mcp_tool: str | None
    args: dict
    status: str  # pending | completed | failed | skipped
    result: dict | None
    error: str | None
    step_id: str | None


class AgentState(TypedDict):
    # Conversation
    messages: Annotated[Sequence[BaseMessage], add_messages]
    session_id: str
    task_id: str

    # Task
    task_description: str
    task_status: str
    autonomy_level: int  # 0-100

    # Steps
    current_step_index: int
    planned_steps: list[Step]
    completed_steps: list[Step]
    failed_steps: list[Step]

    # Context
    personality_mode: str
    active_model: str
    active_mcp_servers: list[str]       # tools from currently ENABLED MCP servers
    configured_mcp_servers: list[str]   # tools from ALL configured MCP servers (enabled or not)
    available_skills: list[str]

    # Skills
    pending_skill_proposals: list[dict]

    # Reflection
    reflection_needed: bool
    reflection_output: str | None

    # Model routing
    model_switch_suggested: bool
    suggested_model: str | None
    switch_reason: str | None

    # Thought stream (streamed live to frontend)
    thoughts: list[str]

    # Error handling
    last_error: str | None
    retry_count: int
    max_retries: int

    # Memory
    short_term_memory: list[dict]   # recent conversation turns for this session
    long_term_memory: list[dict]    # relevant semantic facts from past tasks

    # Step result chaining (step_index → result text)
    step_results: dict

    # Output
    final_answer: str | None
