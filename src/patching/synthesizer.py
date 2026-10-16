"""Surgical patch synthesizer generating line-bounded unified diffs."""

import difflib
import re
from pathlib import Path
from typing import Dict, List, Optional
from src.models.symbols import SymbolTable
from src.models.doc_elements import ParsedDocument
from src.models.drift import DriftType, DocIssue
from src.models.patch import PatchChunk, FilePatch
from src.guardrails.ast_validator import ASTValidator


class PatchSynthesizer:
    """Produces surgical, non-destructive unified diffs resolving detected documentation drift."""

    def __init__(self, symbols: SymbolTable):
        self.symbols = symbols

    def synthesize_patches(self, issues: List[DocIssue], docs_by_path: Dict[str, ParsedDocument]) -> List[FilePatch]:
        """Synthesize file patches for all detected issues grouped by file."""
        issues_by_file: Dict[str, List[DocIssue]] = {}
        for issue in issues:
            issues_by_file.setdefault(issue.file_path, []).append(issue)

        file_patches: List[FilePatch] = []

        for file_path, file_issues in issues_by_file.items():
            doc = docs_by_path.get(file_path)
            if not doc:
                continue

            original_lines = doc.raw_lines.copy()
            modified_lines = doc.raw_lines.copy()
            chunks: List[PatchChunk] = []

            # Sort issues descending by line number so edits do not shift earlier line indices
            sorted_issues = sorted(file_issues, key=lambda x: x.line_start, reverse=True)

            for issue in sorted_issues:
                chunk = self._generate_chunk(issue, modified_lines)
                if chunk:
                    chunks.append(chunk)

            if chunks:
                # Generate unified diff
                diff_gen = difflib.unified_diff(
                    original_lines,
                    modified_lines,
                    fromfile=f"a/{doc.rel_path}",
                    tofile=f"b/{doc.rel_path}",
                    lineterm="",
                )
                unified_diff = "\n".join(diff_gen)

                if unified_diff.strip():
                    file_patches.append(FilePatch(
                        file_path=file_path,
                        rel_path=doc.rel_path,
                        unified_diff=unified_diff,
                        chunks=chunks,
                    ))

        return file_patches

    def _generate_chunk(self, issue: DocIssue, lines: List[str]) -> Optional[PatchChunk]:
        """Modify lines in-place and return a PatchChunk."""
        start_idx = issue.line_start - 1
        end_idx = issue.line_end

        if start_idx < 0 or start_idx >= len(lines):
            return None

        # 1. Missing Parameter in Table
        if issue.drift_type == DriftType.MISSING_PARAMETER:
            fn = self.symbols.lookup_symbol(issue.symbol_name)
            if not fn or not issue.parameter_name:
                return None

            param_obj = next((p for p in fn.parameters if p.name == issue.parameter_name), None)
            if not param_obj:
                return None

            type_hint = param_obj.type_hint or "Any"
            default_val = param_obj.default_val or ("optional" if param_obj.is_optional else "required")
            new_row = f"| `{param_obj.name}` | `{type_hint}` | Parameter description | `{default_val}` |"

            # Insert at the end of table
            table_end = min(end_idx, len(lines))
            orig_text = "\n".join(lines[start_idx:table_end])
            lines.insert(table_end, new_row)
            new_text = "\n".join(lines[start_idx : table_end + 1])

            return PatchChunk(
                file_path=issue.file_path,
                start_line=issue.line_start,
                end_line=issue.line_end + 1,
                original_text=orig_text,
                replacement_text=new_text,
                issue_id=issue.issue_id,
            )

        # 2. Obsolete Parameter in Table
        elif issue.drift_type == DriftType.OBSOLETE_PARAMETER:
            # Find and remove the row containing the obsolete parameter
            target_idx = None
            for idx in range(start_idx, min(end_idx, len(lines))):
                if issue.parameter_name and issue.parameter_name in lines[idx]:
                    target_idx = idx
                    break

            if target_idx is not None:
                removed_line = lines.pop(target_idx)
                return PatchChunk(
                    file_path=issue.file_path,
                    start_line=target_idx + 1,
                    end_line=target_idx + 1,
                    original_text=removed_line,
                    replacement_text="",
                    issue_id=issue.issue_id,
                )

        # 3. Broken Code Example
        elif issue.drift_type == DriftType.BROKEN_EXAMPLE:
            if issue.parameter_name and issue.symbol_name:
                # Look for `obsolete_param=` inside code block
                fn = self.symbols.lookup_symbol(issue.symbol_name)
                # Find matching param or remove
                for idx in range(start_idx, min(end_idx, len(lines))):
                    line = lines[idx]
                    pattern = rf"(\b{re.escape(issue.parameter_name)}\s*=)"
                    if re.search(pattern, line):
                        # Find closest valid parameter or replace with valid name
                        valid_names = fn.get_param_names() if fn else []
                        replacement_param = valid_names[0] if valid_names else "options"
                        new_line = re.sub(pattern, f"{replacement_param}=", line)
                        orig = lines[idx]
                        lines[idx] = new_line
                        return PatchChunk(
                            file_path=issue.file_path,
                            start_line=idx + 1,
                            end_line=idx + 1,
                            original_text=orig,
                            replacement_text=new_line,
                            issue_id=issue.issue_id,
                        )

        # 4. Deleted Symbol Reference
        elif issue.drift_type == DriftType.DELETED_SYMBOL:
            # Insert deprecation alert banner above section
            warning_banner = (
                f"> [!WARNING]\n"
                f"> **Deprecated / Removed Symbol**: `{issue.symbol_name}` is no longer part of the public API.\n"
            )
            orig_text = lines[start_idx]
            lines[start_idx] = f"{warning_banner}\n{orig_text}"
            return PatchChunk(
                file_path=issue.file_path,
                start_line=issue.line_start,
                end_line=issue.line_start,
                original_text=orig_text,
                replacement_text=lines[start_idx],
                issue_id=issue.issue_id,
            )

        return None
