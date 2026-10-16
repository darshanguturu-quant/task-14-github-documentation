"""Static AST parser extracting functions, classes, and parameter signatures."""

import ast
import os
from pathlib import Path
from typing import Dict, List, Optional, Set
from src.config import CODE_EXTENSIONS, IGNORE_DIRS
from src.models.symbols import ParameterInfo, FunctionSymbol, ClassSymbol, SymbolTable


class CodeASTAnalyzer:
    """Recursively parses Python files into structured symbol tables without code execution."""

    def __init__(self, repo_root: Path):
        self.repo_root = Path(repo_root).resolve()

    def analyze_repository(self) -> SymbolTable:
        """Scan all Python files in the repository and build a complete symbol table."""
        functions: Dict[str, FunctionSymbol] = {}
        classes: Dict[str, ClassSymbol] = {}
        all_symbol_names: Set[str] = set()

        for root, dirs, files in os.walk(self.repo_root):
            dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".")]
            for file in files:
                fpath = Path(root) / file
                if fpath.suffix in CODE_EXTENSIONS:
                    try:
                        rel_path = str(fpath.relative_to(self.repo_root)).replace("\\", "/")
                        file_funcs, file_classes = self._parse_file(fpath, rel_path)
                        functions.update(file_funcs)
                        classes.update(file_classes)

                        for fn in file_funcs.values():
                            all_symbol_names.add(fn.name)
                            all_symbol_names.add(fn.qualified_name)
                        for cls in file_classes.values():
                            all_symbol_names.add(cls.name)
                            for m in cls.methods.values():
                                all_symbol_names.add(m.name)
                                all_symbol_names.add(m.qualified_name)
                    except Exception:
                        pass

        return SymbolTable(
            functions=functions,
            classes=classes,
            all_symbol_names=sorted(list(all_symbol_names)),
        )

    def _parse_file(self, file_path: Path, rel_path: str) -> tuple[Dict[str, FunctionSymbol], Dict[str, ClassSymbol]]:
        """Parse a single Python file into AST symbols."""
        functions: Dict[str, FunctionSymbol] = {}
        classes: Dict[str, ClassSymbol] = {}

        content = file_path.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(content, filename=str(file_path))

        mod_name = rel_path.replace("/", ".").replace(".py", "")

        for node in tree.body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                fn_sym = self._extract_function(node, rel_path, mod_name)
                functions[fn_sym.qualified_name] = fn_sym
                functions[fn_sym.name] = fn_sym  # Also index by simple name

            elif isinstance(node, ast.ClassDef):
                cls_sym = ClassSymbol(
                    name=node.name,
                    file_path=rel_path,
                    line_no=node.lineno,
                    docstring=ast.get_docstring(node),
                )
                for item in node.body:
                    if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                        method_sym = self._extract_function(item, rel_path, f"{mod_name}.{node.name}", class_name=node.name)
                        cls_sym.methods[item.name] = method_sym
                        functions[method_sym.qualified_name] = method_sym
                        if item.name not in functions:
                            functions[item.name] = method_sym

                classes[node.name] = cls_sym

        return functions, classes

    def _extract_function(
        self,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
        rel_path: str,
        prefix: str,
        class_name: Optional[str] = None,
    ) -> FunctionSymbol:
        """Extract parameter names, defaults, annotations, and signature from an AST function node."""
        args_node = node.args
        params: List[ParameterInfo] = []

        # Map defaults to positional args (defaults are right-aligned)
        num_args = len(args_node.args)
        num_defaults = len(args_node.defaults)
        default_offset = num_args - num_defaults

        for idx, arg in enumerate(args_node.args):
            pname = arg.arg
            type_hint = ast.unparse(arg.annotation) if arg.annotation else None
            default_val = None
            if idx >= default_offset:
                def_idx = idx - default_offset
                default_val = ast.unparse(args_node.defaults[def_idx])

            params.append(ParameterInfo(
                name=pname,
                type_hint=type_hint,
                default_val=default_val,
                is_optional=bool((default_val is not None) or (type_hint and "Optional" in type_hint)),
            ))

        # Keyword-only arguments
        for idx, kwarg in enumerate(args_node.kwonlyargs):
            kw_name = kwarg.arg
            type_hint = ast.unparse(kwarg.annotation) if kwarg.annotation else None
            default_val = None
            if idx < len(args_node.kw_defaults) and args_node.kw_defaults[idx] is not None:
                default_val = ast.unparse(args_node.kw_defaults[idx])

            params.append(ParameterInfo(
                name=kw_name,
                type_hint=type_hint,
                default_val=default_val,
                is_kwarg=True,
                is_optional=bool(default_val is not None),
            ))

        # Build clean signature string
        param_strs = []
        for p in params:
            if p.name in {"self", "cls"} and class_name:
                continue
            s = p.name
            if p.type_hint:
                s += f": {p.type_hint}"
            if p.default_val is not None:
                s += f" = {p.default_val}"
            param_strs.append(s)

        ret_type = ast.unparse(node.returns) if node.returns else None
        ret_str = f" -> {ret_type}" if ret_type else ""
        signature_str = f"def {node.name}({', '.join(param_strs)}){ret_str}"

        qualified_name = f"{prefix}.{node.name}"

        return FunctionSymbol(
            name=node.name,
            qualified_name=qualified_name,
            file_path=rel_path,
            line_no=node.lineno,
            signature_str=signature_str,
            parameters=params,
            return_type=ret_type,
            docstring=ast.get_docstring(node),
            is_async=isinstance(node, ast.AsyncFunctionDef),
            is_method=class_name is not None,
            class_name=class_name,
        )
