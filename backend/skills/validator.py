import ast
import logging
from core.exceptions import SkillValidationError

logger = logging.getLogger("skill")

FORBIDDEN_NODES = {ast.Delete}
FORBIDDEN_CALLS = {
    "eval", "exec", "compile", "open", "__import__",
    "breakpoint", "input", "vars", "locals", "globals",
}
FORBIDDEN_ATTRS = {"__class__", "__bases__", "__subclasses__", "__mro__"}
FORBIDDEN_IMPORTS = {"os", "sys", "subprocess", "socket", "ctypes", "importlib", "shutil", "pty"}


class SkillValidator:
    def validate(self, code: str) -> tuple[bool, str]:
        try:
            tree = ast.parse(code)
        except SyntaxError as e:
            return False, f"SyntaxError: {e}"

        for node in ast.walk(tree):
            # Check forbidden AST node types
            if type(node) in FORBIDDEN_NODES:
                return False, "Delete statements are not allowed"

            # Check forbidden function calls
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in FORBIDDEN_CALLS:
                    return False, f"Call to '{node.func.id}' is not allowed"
                if isinstance(node.func, ast.Attribute) and node.func.attr in FORBIDDEN_CALLS:
                    return False, f"Attribute call '{node.func.attr}' is not allowed"

            # Check forbidden imports
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                if isinstance(node, ast.Import):
                    names = [alias.name.split(".")[0] for alias in node.names]
                elif isinstance(node, ast.ImportFrom):
                    names = [node.module.split(".")[0]] if node.module else []
                for name in names:
                    if name in FORBIDDEN_IMPORTS:
                        return False, f"Import of '{name}' is not allowed"

            # Check forbidden attribute access
            if isinstance(node, ast.Attribute) and node.attr in FORBIDDEN_ATTRS:
                return False, f"Access to '{node.attr}' is not allowed"

        # Ensure run() function exists
        func_names = [n.name for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        if "run" not in func_names:
            return False, "Skill must define a 'run(args: dict) -> dict' function"

        logger.debug("Skill passed AST validation")
        return True, ""
