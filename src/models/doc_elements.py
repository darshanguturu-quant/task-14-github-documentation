"""Data models for parsed Markdown documentation elements."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DocCodeBlock(BaseModel):
    """An embedded code block inside a Markdown file."""
    language: str
    code: str
    start_line: int  # 1-indexed
    end_line: int    # 1-indexed
    referenced_calls: List[str] = Field(default_factory=list)


class DocTable(BaseModel):
    """A parameter or API table inside a Markdown file."""
    headers: List[str]
    rows: List[List[str]]
    start_line: int
    end_line: int
    associated_symbol: Optional[str] = None


class DocSection(BaseModel):
    """A section of documentation delimited by headings."""
    heading_level: int
    title: str
    start_line: int
    end_line: int
    content: str
    code_blocks: List[DocCodeBlock] = Field(default_factory=list)
    tables: List[DocTable] = Field(default_factory=list)


class ParsedDocument(BaseModel):
    """A fully parsed documentation file."""
    file_path: str
    rel_path: str
    title: str
    raw_lines: List[str] = Field(default_factory=list)
    sections: List[DocSection] = Field(default_factory=list)
    code_blocks: List[DocCodeBlock] = Field(default_factory=list)
    tables: List[DocTable] = Field(default_factory=list)
