class AgentBaseError(Exception):
    pass

class SkillNotFoundError(AgentBaseError):
    pass

class SkillExecutionError(AgentBaseError):
    pass

class SkillValidationError(AgentBaseError):
    pass

class SandboxTimeoutError(AgentBaseError):
    pass

class LLMError(AgentBaseError):
    pass

class MCPServerError(AgentBaseError):
    pass

class PlanningError(AgentBaseError):
    pass
