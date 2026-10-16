"""Tests for Markdown documentation parser."""

from pathlib import Path
from src.analyzers.doc_parser import MarkdownDocParser
from src.models.doc_elements import ParsedDocument


def test_markdown_doc_parser(sample_repo_path: Path):
    parser = MarkdownDocParser()
    doc = parser.parse_file(sample_repo_path / "README.md", sample_repo_path)

    assert "RequestsLite" in doc.title
    assert len(doc.sections) >= 2
    assert len(doc.code_blocks) >= 2
    assert len(doc.tables) >= 1

    # Check table
    tbl = doc.tables[0]
    assert tbl.associated_symbol == "request"
    assert "Parameter" in tbl.headers or "method" in tbl.headers or "url" in tbl.headers or any("Parameter" in h for h in tbl.headers)
    assert tbl.start_line > 0
    assert tbl.end_line >= tbl.start_line

    # Check code block
    cb = doc.code_blocks[0]
    assert cb.language in {"python", "py"}
    assert "request(" in cb.code
    assert cb.start_line > 0
