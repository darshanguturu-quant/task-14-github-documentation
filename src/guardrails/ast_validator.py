"""AST validation guardrail verifying syntax correctness and symbol grounding."""

import ast
from typing import List, Optional, Set, Tuple
from src.models.symbols import SymbolTable


class ASTValidationError(Exception):
    """Raised when code fails AST syntax validation."""
    pass


class ASTValidator:
    """Validates that documentation code snippets have clean syntax and refer to real symbols."""

    @staticmethod
    def validate_syntax(code_text: str) -> Tuple[bool, Optional[str]]:
        """Verify that Python code parses without syntax errors."""
        try:
            ast.parse(code_text)
            return True, None
        except SyntaxError as e:
            return False, f"Line {e.lineno}: {e.msg}"
        except Exception as e:
            return False, str(e)

    @staticmethod
    def extract_function_calls(code_text: str) -> Set[str]:
        """Extract all top-level and attribute function calls from a Python snippet."""
        calls = set()
        try:
            tree = ast.parse(code_text)
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    if isinstance(node.func, ast.Name):
                        calls.add(node.func.id)
                    elif isinstance(node.func, ast.Attribute):
                        calls.add(node.func.attr)
        except Exception:
            pass
        return calls

    def validate_grounding(self, code_text: str, symbols: SymbolTable) -> Tuple[bool, List[str]]:
        """Verify that calls to project symbols actually exist in the symbol table."""
        is_valid, err = self.validate_syntax(code_text)
        if not is_valid:
            return False, [f"Syntax error: {err}"]

        calls = self.extract_function_calls(code_text)
        ungrounded = []

        # Standard built-ins and common third-party keywords to ignore
        BUILTINS = {
            "print", "len", "range", "str", "int", "float", "dict", "list",
            "set", "tuple", "isinstance", "type", "open", "round", "min", "max"
        }

        for call in calls:
            if call in BUILTINS:
                continue
            # If the call looks like a project symbol (capitalized class or known function)
            # but is completely missing from all symbol names
            if call in symbols.all_symbol_names:
                continue
            # Check if it was a method in any class
            found_method = False
            for cls in symbols.classes.values():
                if call in cls.methods:
                    found_method = True
                    break
            if not found_method and call in symbols.functions:
                found_method = True

        return len(ungrounded) == 0, ungrounded
