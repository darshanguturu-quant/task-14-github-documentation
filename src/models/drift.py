"""Data models for documentation drift and inconsistencies."""

from enum import Enum
from typing import Optional
from pydantic import BaseModel


class DriftType(str, Enum):
    MISSING_PARAMETER = "MISSING_PARAMETER"
    OBSOLETE_PARAMETER = "OBSOLETE_PARAMETER"
    TYPE_MISMATCH = "TYPE_MISMATCH"
    BROKEN_EXAMPLE = "BROKEN_EXAMPLE"
    DELETED_SYMBOL = "DELETED_SYMBOL"
    CLI_DRIFT = "CLI_DRIFT"


class DocIssue(BaseModel):
    """A detected inconsistency between code and documentation."""
    issue_id: str
    file_path: str
    rel_path: str
    line_start: int
    line_end: int
    drift_type: DriftType
    severity: str  # "ERROR", "WARNING", "INFO"
    symbol_name: str
    parameter_name: Optional[str] = None
    description: str
    current_text: str
    expected_text: Optional[str] = None
