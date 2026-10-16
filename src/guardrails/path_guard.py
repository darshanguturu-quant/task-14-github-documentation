"""Path boundary and traversal protection guardrails."""

from pathlib import Path


class PathGuard:
    """Ensures file read/write operations never traverse outside the repository boundary."""

    def __init__(self, repo_root: Path):
        self.repo_root = Path(repo_root).resolve()
        if not self.repo_root.is_dir():
            raise NotADirectoryError(f"Repository root is not a valid directory: {self.repo_root}")

    def safe_resolve(self, target_path: Path | str) -> Path:
        """Resolve path and verify it is strictly within the repository root."""
        resolved = (self.repo_root / target_path).resolve()
        try:
            resolved.relative_to(self.repo_root)
        except ValueError:
            raise PermissionError(
                f"Path traversal detected: '{target_path}' resolves outside repository root '{self.repo_root}'"
            )
        return resolved
