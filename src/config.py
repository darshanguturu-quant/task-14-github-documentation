"""Configuration, directory boundaries, and severity thresholds for GitHub Documentation Agent."""

from pathlib import Path
from typing import Set

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
OUTPUT_DIR = PROJECT_ROOT / "output"

# Supported file extensions
DOC_EXTENSIONS: Set[str] = {".md", ".markdown", ".rst"}
CODE_EXTENSIONS: Set[str] = {".py"}

# Directories to ignore
IGNORE_DIRS: Set[str] = {
    ".git", ".venv", "venv", "env", "__pycache__", ".pytest_cache",
    "node_modules", "dist", "build", ".eggs", ".mypy_cache", ".ruff_cache",
    ".gemini", ".agents"
}

# Drift severity levels
SEVERITY_ERROR = "ERROR"      # Broken syntax, deleted function referenced
SEVERITY_WARNING = "WARNING"  # Missing parameter, obsolete parameter
SEVERITY_INFO = "INFO"        # Formatting or minor type mismatch
