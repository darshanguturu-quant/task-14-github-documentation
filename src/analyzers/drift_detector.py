"""Documentation drift and inconsistency detection engine."""

import ast
import re
from typing import List, Optional, Set
from src.config import SEVERITY_ERROR, SEVERITY_WARNING, SEVERITY_INFO
from src.models.symbols import SymbolTable, FunctionSymbol
from src.models.doc_elements import ParsedDocument, DocTable, DocCodeBlock
from src.models.drift import DriftType, DocIssue
from src.guardrails.ast_validator import ASTValidator


class DriftDetector:
    """Detects discrepancies between active codebase AST and Markdown documentation."""

    def __init__(self, symbols: SymbolTable):
        self.symbols = symbols

    def detect_drift(self, docs: List[ParsedDocument]) -> List[DocIssue]:
        """Analyze all parsed documents and return list of detected drift issues."""
        issues: List[DocIssue] = []

        for doc in docs:
            # 1. Inspect parameter tables
            issues.extend(self._inspect_tables(doc))

            # 2. Inspect embedded code examples
            issues.extend(self._inspect_code_blocks(doc))

            # 3. Inspect section headings for deleted symbols
            issues.extend(self._inspect_headings(doc))

        return issues

    def _inspect_tables(self, doc: ParsedDocument) -> List[DocIssue]:
        """Check if parameter tables reflect current code AST arguments."""
        issues: List[DocIssue] = []

        for tbl in doc.tables:
            if not tbl.associated_symbol:
                continue

            fn = self.symbols.lookup_symbol(tbl.associated_symbol)
            if not fn:
                continue

            # Determine which column is parameter name
            param_col_idx = 0
            for idx, h in enumerate(tbl.headers):
                if any(k in h.lower() for k in ["param", "argument", "name", "field"]):
                    param_col_idx = idx
                    break

            documented_params: Set[str] = set()
            for row in tbl.rows:
                if len(row) > param_col_idx:
                    raw_name = re.sub(r"[`*]", "", row[param_col_idx]).strip()
                    if raw_name:
                        documented_params.add(raw_name)

            code_params = set(fn.get_param_names())

            # Check for obsolete parameters (in doc, but deleted from code)
            for dp in documented_params:
                if dp not in code_params:
                    issues.append(DocIssue(
                        issue_id=f"obs_param_{tbl.associated_symbol}_{dp}",
                        file_path=doc.file_path,
                        rel_path=doc.rel_path,
                        line_start=tbl.start_line,
                        line_end=tbl.end_line,
                        drift_type=DriftType.OBSOLETE_PARAMETER,
                        severity=SEVERITY_WARNING,
                        symbol_name=tbl.associated_symbol,
                        parameter_name=dp,
                        description=f"Parameter '{dp}' documented in table for '{tbl.associated_symbol}' no longer exists in code.",
                        current_text=dp,
                        expected_text=None,
                    ))

            # Check for missing parameters (in code, but omitted from doc table)
            for cp in fn.parameters:
                if cp.name in {"self", "cls"}:
                    continue
                if cp.name not in documented_params:
                    severity = SEVERITY_ERROR if not cp.is_optional else SEVERITY_WARNING
                    issues.append(DocIssue(
                        issue_id=f"miss_param_{tbl.associated_symbol}_{cp.name}",
                        file_path=doc.file_path,
                        rel_path=doc.rel_path,
                        line_start=tbl.start_line,
                        line_end=tbl.end_line,
                        drift_type=DriftType.MISSING_PARAMETER,
                        severity=severity,
                        symbol_name=tbl.associated_symbol,
                        parameter_name=cp.name,
                        description=f"Parameter '{cp.name}' ({cp.type_hint or 'Any'}) added to code '{tbl.associated_symbol}' is missing from documentation table.",
                        current_text="",
                        expected_text=f"| `{cp.name}` | `{cp.type_hint or 'Any'}` | Parameter description | `{cp.default_val or 'required'}` |",
                    ))

        return issues

    def _inspect_code_blocks(self, doc: ParsedDocument) -> List[DocIssue]:
        """Check if embedded Python code blocks have valid syntax and valid calls."""
        issues: List[DocIssue] = []

        for cb in doc.code_blocks:
            if cb.language not in {"python", "py"}:
                continue

            # 1. Syntax check
            is_valid, err = ASTValidator.validate_syntax(cb.code)
            if not is_valid:
                issues.append(DocIssue(
                    issue_id=f"syntax_err_line_{cb.start_line}",
                    file_path=doc.file_path,
                    rel_path=doc.rel_path,
                    line_start=cb.start_line,
                    line_end=cb.end_line,
                    drift_type=DriftType.BROKEN_EXAMPLE,
                    severity=SEVERITY_ERROR,
                    symbol_name="syntax",
                    description=f"Code example has syntax error: {err}",
                    current_text=cb.code,
                    expected_text=None,
                ))
                continue

            # 2. Inspect function calls inside the snippet
            try:
                tree = ast.parse(cb.code)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Call):
                        func_name = None
                        if isinstance(node.func, ast.Name):
                            func_name = node.func.id
                        elif isinstance(node.func, ast.Attribute):
                            func_name = node.func.attr

                        if not func_name:
                            continue

                        fn = self.symbols.lookup_symbol(func_name)
                        if fn:
                            # Check kwargs passed to function
                            valid_param_names = set(fn.get_param_names())
                            for kw in node.keywords:
                                if kw.arg and kw.arg not in valid_param_names:
                                    issues.append(DocIssue(
                                        issue_id=f"broken_kwarg_{func_name}_{kw.arg}",
                                        file_path=doc.file_path,
                                        rel_path=doc.rel_path,
                                        line_start=cb.start_line,
                                        line_end=cb.end_line,
                                        drift_type=DriftType.BROKEN_EXAMPLE,
                                        severity=SEVERITY_ERROR,
                                        symbol_name=func_name,
                                        parameter_name=kw.arg,
                                        description=f"Code example calls '{func_name}' with obsolete or non-existent argument '{kw.arg}'.",
                                        current_text=f"{kw.arg}=",
                                        expected_text=None,
                                    ))
            except Exception:
                pass

        return issues

    STOP_WORDS = {
        "api", "reference", "guide", "overview", "quickstart", "installation",
        "introduction", "usage", "summary", "features", "license", "contributing",
        "getting", "started", "table", "contents", "client", "session", "request",
        "requests", "true", "false", "none", "function", "method", "class"
    }

    def _inspect_headings(self, doc: ParsedDocument) -> List[DocIssue]:
        """Check for section headings documenting symbols that were deleted."""
        issues: List[DocIssue] = []

        for sec in doc.sections:
            sym_name = None
            match = re.search(r"`([a-zA-Z0-9_]+)`", sec.title)
            if match:
                sym_name = match.group(1)
            else:
                m2 = re.search(r"\b([a-zA-Z0-9_]+)\b\s+(?:Function|Method|Class)", sec.title)
                if m2:
                    sym_name = m2.group(1)
                else:
                    m3 = re.search(r"###?\s*([a-zA-Z0-9_]+)\s*\(", sec.title)
                    if m3:
                        sym_name = m3.group(1)

            if sym_name and sym_name.lower() not in self.STOP_WORDS:
                # If it looks like a function / class name and is prefixed as API docs
                if ("api" in doc.rel_path.lower() or "reference" in doc.rel_path.lower() or "quickstart" in doc.rel_path.lower()) and len(sym_name) > 3:
                    # Check if symbol existed previously but deleted
                    if sym_name not in self.symbols.all_symbol_names:
                        issues.append(DocIssue(
                            issue_id=f"deleted_sym_{sym_name}",
                            file_path=doc.file_path,
                            rel_path=doc.rel_path,
                            line_start=sec.start_line,
                            line_end=sec.end_line,
                            drift_type=DriftType.DELETED_SYMBOL,
                            severity=SEVERITY_ERROR,
                            symbol_name=sym_name,
                            description=f"Documentation references symbol '{sym_name}', which no longer exists in codebase.",
                            current_text=sec.title,
                            expected_text=None,
                        ))

        return issues
