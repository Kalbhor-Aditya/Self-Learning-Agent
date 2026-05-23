REFLECTION_PROMPT = """You are an AI agent reflecting on a completed task to identify improvements.

Task: {task_description}
Status: {status}
Steps completed: {completed_steps}
Failed steps: {failed_steps}
Skills used: {skills_used}

Analyze what went well and what could be improved. If a step failed or was difficult, consider whether a new skill would help.

Respond in JSON:
{{
  "summary": "brief summary of what happened",
  "successes": ["what worked well"],
  "failures": ["what failed or was difficult"],
  "proposed_skills": [
    {{
      "description": "what skill would help",
      "reason": "why it's needed"
    }}
  ],
  "learning": "key insight for future tasks"
}}"""
