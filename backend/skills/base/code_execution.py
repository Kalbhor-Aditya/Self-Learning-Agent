import logging
import io
import sys
import traceback

logger = logging.getLogger("skill")


def _run_code(code: str) -> tuple[bool, str, str]:
    """Execute code, return (success, output, error)."""
    from RestrictedPython import compile_restricted, safe_builtins, safe_globals
    from RestrictedPython.PrintCollector import PrintCollector

    try:
        byte_code = compile_restricted(code, filename="<sandbox>", mode="exec")
    except SyntaxError as e:
        return False, "", f"SyntaxError: {e}"

    printer = PrintCollector()
    exec_globals = {
        "__builtins__": safe_builtins,
        "_print_": printer,
        "_getiter_": iter,
        "_getattr_": getattr,
        "_write_": lambda x: x,
        "_getitem_": lambda obj, key: obj[key],
        "_inplacevar_": lambda op, x, y: x + y if op == "+=" else x,
    }

    try:
        exec(byte_code, exec_globals)
        output = printer._str if hasattr(printer, "_str") else str(printer)
        result_var = exec_globals.get("result", output.strip() or "Code executed successfully")
        logger.info(f"code_execution: success, output={len(output)} chars")
        return True, str(result_var), ""
    except Exception as e:
        err = traceback.format_exc(limit=3)
        logger.warning(f"code_execution runtime error: {e}")
        return False, "", f"{type(e).__name__}: {e}\n{err}"


def run(args: dict) -> dict:
    """Execute or verify Python code in a sandboxed environment."""
    operation = args.get("operation", "execute")
    code = args.get("code", "")

    if not code:
        return {"success": False, "result": None, "error": "code is required"}

    if operation == "execute":
        success, output, error = _run_code(code)
        if success:
            return {"success": True, "result": output, "error": None}
        return {"success": False, "result": None, "error": error}

    elif operation == "verify":
        # Run code and check output matches expected_output
        expected = str(args.get("expected_output", "")).strip()
        success, output, error = _run_code(code)

        if not success:
            return {
                "success": False,
                "result": {"passed": False, "reason": f"Execution error: {error}"},
                "error": None,
            }

        actual = output.strip()
        if expected:
            passed = actual == expected
            return {
                "success": True,
                "result": {
                    "passed": passed,
                    "actual_output": actual,
                    "expected_output": expected,
                    "reason": "Output matches" if passed else f"Expected '{expected}', got '{actual}'",
                },
                "error": None,
            }
        # No expected output — just check it ran without error
        return {
            "success": True,
            "result": {"passed": True, "output": actual, "reason": "Code executed without errors"},
            "error": None,
        }

    elif operation == "syntax_check":
        try:
            compile(code, "<check>", "exec")
            return {"success": True, "result": "Syntax OK", "error": None}
        except SyntaxError as e:
            return {"success": False, "result": None, "error": f"SyntaxError at line {e.lineno}: {e.msg}"}

    else:
        return {"success": False, "result": None, "error": f"Unknown operation '{operation}'. Available: execute, verify, syntax_check"}
