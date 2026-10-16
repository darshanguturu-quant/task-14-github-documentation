"""Data models for documentation discovery and search."""

from typing import List
from pydantic import BaseModel, Field


class DocSearchMatch(BaseModel):
    """A matched section in the documentation."""
    file_path: str
    rel_path: str
    section_title: str
    start_line: int
    end_line: int
    snippet: str
    relevance_score: float
    matched_tokens: List[str] = Field(default_factory=list)


class DocSearchResult(BaseModel):
    """Aggregate search result across all documentation files."""
    query: str
    total_matches: int
    matches: List[DocSearchMatch] = Field(default_factory=list)
