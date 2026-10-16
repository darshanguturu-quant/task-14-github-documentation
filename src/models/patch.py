"""Data models for surgical documentation patches."""

from typing import List, Optional
from pydantic import BaseModel, Field


class PatchChunk(BaseModel):
    """A line-bounded surgical replacement chunk."""
    file_path: str
    start_line: int  # 1-indexed
    end_line: int    # 1-indexed
    original_text: str
    replacement_text: str
    issue_id: Optional[str] = None


class FilePatch(BaseModel):
    """Collection of chunks and unified diff for a single file."""
    file_path: str
    rel_path: str
    unified_diff: str
    chunks: List[PatchChunk] = Field(default_factory=list)


class PatchResult(BaseModel):
    """Overall outcome of a patch application."""
    success: bool
    files_patched: List[str] = Field(default_factory=list)
    total_issues_resolved: int = 0
    errors: List[str] = Field(default_factory=list)
