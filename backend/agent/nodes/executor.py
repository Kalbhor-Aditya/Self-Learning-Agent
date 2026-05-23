import re
import logging
from agent.state import AgentState, Step
from skills.executor import SkillExecutor
from core.exceptions import SkillNotFoundError

logger = logging.getLogger("agent")

# MCP tool name → (fallback_skill, arg_transformer)
MCP_TO_SKILL: dict = {
    "fetch":              ("http_request", lambda a: {"url": a.get("url", ""), "method": "GET"}),
    "read_file":          ("file_ops",     lambda a: {"operation": "read",   "path": a.get("path", "")}),
    "write_file":         ("file_ops",     lambda a: {"operation": "write",  "path": a.get("path", ""), "content": a.get("content", "")}),
    "list_directory":     ("file_ops",     lambda a: {"operation": "list",   "path": a.get("path", ".")}),
    "create_file":        ("file_ops",     lambda a: {"operation": "create", "path": a.get("path", ""), "content": a.get("content", "")}),
    "search_web":         ("web_search",   lambda a: {"query": a.get("query", "")}),
    "sequentialthinking": (None,           None),
}

# MCP tool → (server_name in DB, human-readable display name)
MCP_TOOL_TO_SERVER: dict[str, tuple[str, str]] = {
    "fetch":              ("web_fetch",          "Web Fetch"),
    "search_web":         ("web_fetch",          "Web Fetch"),
    "read_file":          ("filesystem",         "Filesystem"),
    "write_file":         ("filesystem",         "Filesystem"),
    "list_directory":     ("filesystem",         "Filesystem"),
    "create_file":        ("filesystem",         "Filesystem"),
    "git_status":         ("git",                "Git"),
    "git_diff":           ("git",                "Git"),
    "git_log":            ("git",                "Git"),
    "create_entities":    ("memory",             "Memory"),
    "search_nodes":       ("memory",             "Memory"),
    "sequentialthinking": ("sequential_thinking","Sequential Thinking"),
}

# Base skills that are gated by a configured MCP server when that server exists in the DB.
# If the MCP server is configured (in DB) but disabled → block the skill and suggest enabling.
SKILL_MCP_GATE: dict[str, tuple[str, str]] = {
    "web_search":   ("web_fetch", "Web Fetch"),
    "http_request": ("web_fetch", "Web Fetch"),
}


def _resolve_args(args: dict, step_results: dict) -> dict:
    resolved = {}
    for k, v in args.items():
        if isinstance(v, str):
            def replace_ref(m: re.Match) -> str:
                idx = int(m.group(1))
                return step_results.get(idx, m.group(0))
            v = re.sub(r'\{\{step_(\d+)_result\}\}', replace_ref, v)
        resolved[k] = v
    return resolved


def _mcp_disabled_result(tool_or_skill: str, server_name: str, display_name: str) -> dict:
    return {
        "current_step_index": None,   # caller fills this
        "mcp_blocked": True,
        "mcp_suggestion": {
            "server_name": server_name,
            "display_name": display_name,
            "tool": tool_or_skill,
        },
        "error_msg": (
            f"⚠️ **{display_name} MCP server is disabled.**\n\n"
            f"This step requires the **{display_name}** MCP server to be enabled. "
            f"Go to the **MCP panel** and toggle it ON to proceed."
        ),
    }


async def executor_node(state: AgentState, skill_executor: SkillExecutor, llm=None) -> dict:
    planned = state.get("planned_steps", [])
    idx = state.get("current_step_index", 0)

    if idx >= len(planned):
        logger.info("[EXECUTOR] All steps completed")
        return {"task_status": "reflecting", "reflection_needed": True}

    step = planned[idx]
    logger.info(f"[EXECUTOR] Step {idx + 1}/{len(planned)}: {step['description']}")

    thoughts = list(state.get("thoughts", []))
    skill_name = step.get("skill")
    mcp_tool = step.get("mcp_tool")
    completed = list(state.get("completed_steps", []))
    failed = list(state.get("failed_steps", []))
    step_results = dict(state.get("step_results", {}))
    active_mcp = set(state.get("active_mcp_servers", []))
    configured_mcp = set(state.get("configured_mcp_servers", []))
    mcp_suggestions: list[dict] = []

    step = dict(step)
    step["args"] = _resolve_args(step.get("args", {}), step_results)

    # ── MCP tool handling ──────────────────────────────────────────────────────
    if not skill_name and mcp_tool:
        if mcp_tool in active_mcp:
            # Server is enabled → route to fallback skill
            mapping = MCP_TO_SKILL.get(mcp_tool)
            if mapping and mapping[0]:
                skill_name = mapping[0]
                step["args"] = mapping[1](step.get("args", {}))
                logger.info(f"[EXECUTOR] MCP '{mcp_tool}' → skill '{skill_name}'")
                thoughts.append(f"MCP '{mcp_tool}' → '{skill_name}'")
            elif mapping and mapping[0] is None:
                skill_name = None   # pure-reasoning MCP (sequentialthinking)
        elif mcp_tool in configured_mcp:
            # Server is configured but disabled → block + suggest
            srv, disp = MCP_TOOL_TO_SERVER.get(mcp_tool, (mcp_tool, mcp_tool))
            blocked = _mcp_disabled_result(mcp_tool, srv, disp)
            step["status"] = "blocked"
            step["error"] = blocked["error_msg"]
            failed.append(step)
            mcp_suggestions.append(blocked["mcp_suggestion"])
            thoughts.append(f"⚠️ {disp} MCP is disabled — suggest enabling it")
            logger.warning(f"[EXECUTOR] MCP '{mcp_tool}' blocked — server '{srv}' is disabled")
            return {
                "current_step_index": idx + 1,
                "completed_steps": completed,
                "failed_steps": failed,
                "thoughts": thoughts,
                "task_status": "executing",
                "last_error": blocked["error_msg"],
                "step_results": step_results,
                "mcp_suggestions": mcp_suggestions,
            }
        else:
            # MCP tool not configured at all — fall through to skill if available
            mapping = MCP_TO_SKILL.get(mcp_tool)
            if mapping and mapping[0]:
                skill_name = mapping[0]
                step["args"] = mapping[1](step.get("args", {}))

    # ── Base skill MCP gating ──────────────────────────────────────────────────
    # If a skill is gated by an MCP server that is configured (in DB) but disabled → block.
    if skill_name and skill_name in SKILL_MCP_GATE:
        required_server, display_name = SKILL_MCP_GATE[skill_name]
        # Get all tool names for this server so we can check configured_mcp
        server_tools = {t for t, (s, _) in MCP_TOOL_TO_SERVER.items() if s == required_server}
        server_is_configured = bool(server_tools & configured_mcp)
        server_is_active = bool(server_tools & active_mcp)

        if server_is_configured and not server_is_active:
            blocked = _mcp_disabled_result(skill_name, required_server, display_name)
            step["status"] = "blocked"
            step["error"] = blocked["error_msg"]
            failed.append(step)
            mcp_suggestions.append(blocked["mcp_suggestion"])
            thoughts.append(f"⚠️ {display_name} MCP is disabled — suggest enabling it")
            logger.warning(f"[EXECUTOR] Skill '{skill_name}' blocked — MCP '{required_server}' disabled")
            return {
                "current_step_index": idx + 1,
                "completed_steps": completed,
                "failed_steps": failed,
                "thoughts": thoughts,
                "task_status": "executing",
                "last_error": blocked["error_msg"],
                "step_results": step_results,
                "mcp_suggestions": mcp_suggestions,
            }

    # ── MISSING skill marker ───────────────────────────────────────────────────
    if skill_name == "MISSING":
        logger.warning(f"[EXECUTOR] Step {idx + 1} needs missing skill: {step['description']}")
        step["status"] = "skipped"
        step["error"] = "Missing skill — proposing new skill"
        failed.append(step)
        thoughts.append(f"Skill gap detected for: {step['description'][:60]}")
        return {
            "current_step_index": idx + 1,
            "completed_steps": completed,
            "failed_steps": failed,
            "last_error": f"Missing skill for: {step['description']}",
            "thoughts": thoughts,
            "task_status": "executing",
            "step_results": step_results,
            "mcp_suggestions": mcp_suggestions,
        }

    # ── Execute skill ──────────────────────────────────────────────────────────
    if skill_name:
        try:
            result = await skill_executor.execute(skill_name, step["args"])
            step["status"] = "completed" if result.get("success") else "failed"
            step["result"] = result

            if result.get("success"):
                completed.append(step)
                result_preview = str(result.get("result", ""))[:80]
                logger.info(f"[EXECUTOR] ✓ Step {idx + 1} via skill '{skill_name}'")
                thoughts.append(f"✓ {skill_name}: {result_preview}")
                step_results[step.get("step_index", idx)] = str(result.get("result", ""))
            else:
                failed.append(step)
                err = result.get("error", "")
                logger.warning(f"[EXECUTOR] ✗ Step {idx + 1} failed: {err}")
                thoughts.append(f"✗ {skill_name} failed: {err[:80]}")

        except SkillNotFoundError:
            logger.warning(f"[EXECUTOR] Skill '{skill_name}' not found — marking for proposal")
            step["status"] = "skipped"
            step["error"] = f"Skill '{skill_name}' not found"
            step["skill"] = "MISSING"
            failed.append(step)
            thoughts.append(f"Skill '{skill_name}' not found — flagging for auto-proposal")

        except Exception as e:
            logger.error(f"[EXECUTOR] Unexpected error in '{skill_name}': {e}")
            step["status"] = "failed"
            step["error"] = str(e)
            failed.append(step)
            thoughts.append(f"Error in '{skill_name}': {str(e)[:80]}")

    # ── LLM reasoning step (skill=null) ───────────────────────────────────────
    else:
        if llm:
            try:
                prior_results = "\n".join(
                    f"Step {k} result: {v[:200]}" for k, v in step_results.items()
                ) if step_results else ""
                prompt = f"""You are completing one step of a multi-step task.

Overall task: {state['task_description']}
Step to complete: {step['description']}
{f"Prior step results:{chr(10)}{prior_results}" if prior_results else ""}

Provide the direct output for this step. Be complete and detailed:"""
                result_text = await llm.chat(
                    [{"role": "user", "content": prompt}],
                    temperature=0.5,
                    max_tokens=1500,
                )
                logger.info(f"[EXECUTOR] ✓ Step {idx + 1} via LLM reasoning")
                thoughts.append(f"✓ reasoning: {result_text[:80]}")
            except Exception as e:
                logger.error(f"[EXECUTOR] LLM reasoning failed: {e}")
                result_text = f"Reasoning step failed: {e}"
                thoughts.append(f"✗ reasoning failed: {str(e)[:60]}")
        else:
            result_text = f"Completed: {step['description']}"

        step["status"] = "completed"
        step["result"] = {"success": True, "result": result_text}
        completed.append(step)
        step_results[step.get("step_index", idx)] = result_text

    return {
        "current_step_index": idx + 1,
        "completed_steps": completed,
        "failed_steps": failed,
        "thoughts": thoughts,
        "task_status": "executing",
        "last_error": None,
        "step_results": step_results,
        "mcp_suggestions": mcp_suggestions,
    }
