SKILL_GENERATION_PROMPT = """You are an expert Python developer generating a skill module for an AI agent system.

A skill is a Python module with a single `run(args: dict) -> dict` function.
The function must return {{"success": bool, "result": any, "error": str | None}}.

Skill requirement: {skill_description}

Context (why this skill is needed): {context}

Rules:
- Only use standard library modules or: requests, httpx, duckduckgo_search, beautifulsoup4
- No file system writes outside of a temp directory
- No shell execution (no subprocess, os.system)
- Handle all exceptions and return {{"success": False, "result": None, "error": "..."}} on failure
- The function signature must be exactly: def run(args: dict) -> dict:
- Include type hints and a short docstring

Respond with ONLY valid Python code, no markdown fences:"""

SKILL_METADATA_PROMPT = """Extract metadata for this Python skill:

```python
{code}
```

Respond in JSON:
{{
  "name": "snake_case_skill_name",
  "description": "one sentence description",
  "tags": ["tag1", "tag2"],
  "parameters_schema": {{
    "param_name": {{"type": "string", "description": "what it does", "required": true}}
  }}
}}"""
