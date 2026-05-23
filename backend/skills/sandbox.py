import logging
import time
import threading
from dataclasses import dataclass

logger = logging.getLogger("skill")


@dataclass
class SandboxResult:
    passed: bool
    output: str
    error: str | None
    duration_ms: int


class SkillSandbox:
    """
    Executes LLM-generated skill code in a daemon thread with a timeout.
    Security is handled by SkillValidator (AST checks) before this runs.
    We use plain exec() so all standard imports (logging, json, re, etc.) work.
    """

    def __init__(self, timeout_seconds: int = 10):
        self.timeout = timeout_seconds

    def test(self, code: str, test_args: dict | None = None) -> SandboxResult:
        start = time.time()
        args = test_args or {
            "query": "test",
            "text": "hello world",
            "key": "test_key",
            "operation": "get",
        }
        result_holder: dict = {"output": "", "error": None, "completed": False}

        def _run():
            try:
                local_ns: dict = {}
                exec(compile(code, "<sandbox>", "exec"), local_ns)  # noqa: S102
                run_fn = local_ns.get("run")
                if run_fn and callable(run_fn):
                    out = run_fn(args)
                    result_holder["output"] = str(out)
                    result_holder["completed"] = True
                else:
                    result_holder["error"] = "No callable run() function found"
            except Exception as e:
                result_holder["error"] = str(e)

        thread = threading.Thread(target=_run, daemon=True)
        thread.start()
        thread.join(timeout=self.timeout)

        duration_ms = int((time.time() - start) * 1000)

        if not result_holder["completed"] and not result_holder["error"]:
            logger.warning(f"Sandbox timeout after {self.timeout}s")
            return SandboxResult(
                passed=False, output="", error=f"Timeout after {self.timeout}s", duration_ms=duration_ms
            )

        if result_holder["error"]:
            logger.warning(f"Sandbox error: {result_holder['error']}")
            return SandboxResult(
                passed=False, output="", error=result_holder["error"], duration_ms=duration_ms
            )

        logger.info(f"Sandbox passed in {duration_ms}ms")
        return SandboxResult(
            passed=True, output=result_holder["output"], error=None, duration_ms=duration_ms
        )
