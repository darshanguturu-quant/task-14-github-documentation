"""Markdown documentation parser tracking structural headings, code blocks, and tables with line numbers."""

import re
from pathlib import Path
from typing import List, Optional
from src.models.doc_elements import DocCodeBlock, DocTable, DocSection, ParsedDocument
from src.guardrails.ast_validator import ASTValidator


class MarkdownDocParser:
    """Parses markdown files into structured sections, code blocks, and parameter tables."""

    TABLE_SEP_REGEX = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|?\s*:?-+:?\s*)+\|?\s*$")

    def parse_file(self, file_path: Path, repo_root: Path) -> ParsedDocument:
        """Parse a single Markdown file."""
        file_path = Path(file_path).resolve()
        rel_path = str(file_path.relative_to(repo_root)).replace("\\", "/")

        content = file_path.read_text(encoding="utf-8", errors="ignore")
        lines = content.splitlines()

        title = file_path.stem
        sections: List[DocSection] = []
        code_blocks: List[DocCodeBlock] = []
        tables: List[DocTable] = []

        curr_section_title = "Overview"
        curr_section_level = 1
        curr_section_start = 1
        curr_section_lines = []

        in_code_block = False
        code_lang = ""
        code_start_line = 0
        code_lines = []

        in_table = False
        table_start_line = 0
        table_headers = []
        table_rows = []

        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()

            # Handle Fenced Code Blocks
            if stripped.startswith("```"):
                curr_section_lines.append(line)
                if not in_code_block:
                    in_code_block = True
                    code_lang = stripped.lstrip("`").strip().lower()
                    code_start_line = idx
                    code_lines = []
                    continue
                else:
                    in_code_block = False
                    block_text = "\n".join(code_lines)
                    calls = list(ASTValidator.extract_function_calls(block_text)) if code_lang in {"python", "py", ""} else []
                    cb = DocCodeBlock(
                        language=code_lang or "text",
                        code=block_text,
                        start_line=code_start_line,
                        end_line=idx,
                        referenced_calls=calls,
                    )
                    code_blocks.append(cb)
                    continue

            if in_code_block:
                code_lines.append(line)
                curr_section_lines.append(line)
                continue

            # Handle Markdown Headings
            if stripped.startswith("#"):
                match = re.match(r"^(#+)\s+(.+)$", stripped)
                if match:
                    # Close previous section if any
                    if curr_section_lines:
                        sections.append(DocSection(
                            heading_level=curr_section_level,
                            title=curr_section_title,
                            start_line=curr_section_start,
                            end_line=idx - 1,
                            content="\n".join(curr_section_lines),
                        ))
                    curr_section_level = len(match.group(1))
                    curr_section_title = match.group(2).strip()
                    curr_section_start = idx
                    curr_section_lines = [line]
                    if curr_section_level == 1 and title == file_path.stem:
                        title = curr_section_title
                    continue

            # Handle Markdown Tables
            if "|" in stripped and not in_code_block:
                curr_section_lines.append(line)
                cells = [c.strip() for c in stripped.strip("|").split("|")]
                if not in_table:
                    # Check if next line might be a separator
                    if idx < len(lines) and self.TABLE_SEP_REGEX.match(lines[idx].strip()):
                        in_table = True
                        table_start_line = idx
                        table_headers = cells
                        table_rows = []
                        continue
                elif self.TABLE_SEP_REGEX.match(stripped):
                    # Table separator row, ignore
                    continue
                else:
                    table_rows.append(cells)
                    continue
            else:
                if in_table:
                    # Table ended on previous line
                    dt = DocTable(
                        headers=table_headers,
                        rows=table_rows,
                        start_line=table_start_line,
                        end_line=idx - 1,
                        associated_symbol=self._extract_symbol_from_title(curr_section_title),
                    )
                    tables.append(dt)
                    in_table = False

                curr_section_lines.append(line)

        # Close pending table if file ends with table
        if in_table:
            tables.append(DocTable(
                headers=table_headers,
                rows=table_rows,
                start_line=table_start_line,
                end_line=len(lines),
                associated_symbol=self._extract_symbol_from_title(curr_section_title),
            ))

        # Close final section
        if curr_section_lines:
            sections.append(DocSection(
                heading_level=curr_section_level,
                title=curr_section_title,
                start_line=curr_section_start,
                end_line=len(lines),
                content="\n".join(curr_section_lines),
            ))

        # Associate blocks and tables with each enclosing section
        for sec in sections:
            sec.code_blocks = [cb for cb in code_blocks if sec.start_line <= cb.start_line and cb.end_line <= sec.end_line]
            sec.tables = [tbl for tbl in tables if sec.start_line <= tbl.start_line and tbl.end_line <= sec.end_line]

        return ParsedDocument(
            file_path=str(file_path),
            rel_path=rel_path,
            title=title,
            raw_lines=lines,
            sections=sections,
            code_blocks=code_blocks,
            tables=tables,
        )

    def _extract_symbol_from_title(self, title: str) -> Optional[str]:
        """Attempt to extract function or class name from heading (e.g., `client.request(method, url)`)."""
        match = re.search(r"([a-zA-Z0-9_]+)\s*\(", title)
        if match:
            return match.group(1)
        # Check backticked symbol `Session` or `request`
        bt_match = re.search(r"`([a-zA-Z0-9_]+)`", title)
        if bt_match:
            return bt_match.group(1)
        # Fallback to single word heading
        clean = title.strip()
        if re.match(r"^[a-zA-Z0-9_]+$", clean):
            return clean
        return None
