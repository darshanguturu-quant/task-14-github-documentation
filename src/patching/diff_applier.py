"""Atomic file diff applier applying surgical documentation patches safely."""

import os
import tempfile
from pathlib import Path
from typing import List
from src.models.patch import FilePatch, PatchResult
from src.guardrails.path_guard import PathGuard


class DiffApplier:
    """Applies verified surgical patches atomically to repository documentation files."""

    def __init__(self, path_guard: PathGuard):
        self.path_guard = path_guard

    def apply_patches(self, patches: List[FilePatch]) -> PatchResult:
        """Apply all given file patches to disk."""
        files_patched: List[str] = []
        issues_resolved = 0
        errors: List[str] = []

        for fp in patches:
            try:
                target_path = self.path_guard.safe_resolve(fp.file_path)
                if not target_path.is_file():
                    errors.append(f"Target file not found: {fp.file_path}")
                    continue

                content = target_path.read_text(encoding="utf-8")
                lines = content.splitlines()

                # Sort chunks by start_line descending
                sorted_chunks = sorted(fp.chunks, key=lambda c: c.start_line, reverse=True)

                for chunk in sorted_chunks:
                    s_idx = chunk.start_line - 1
                    e_idx = chunk.end_line - 1

                    if chunk.replacement_text == "":
                        # Deletion of lines
                        if 0 <= s_idx < len(lines):
                            lines.pop(s_idx)
                            issues_resolved += 1
                    else:
                        # Replacement or insertion
                        repl_lines = chunk.replacement_text.splitlines()
                        lines[s_idx : e_idx + 1] = repl_lines
                        issues_resolved += 1

                new_content = "\n".join(lines) + ("\n" if content.endswith("\n") else "")

                # Atomic write via temporary file
                parent_dir = target_path.parent
                with tempfile.NamedTemporaryFile("w", dir=str(parent_dir), delete=False, encoding="utf-8") as tf:
                    tf.write(new_content)
                    temp_name = tf.name

                # Atomic replacement
                os.replace(temp_name, str(target_path))
                files_patched.append(fp.rel_path)

            except Exception as e:
                errors.append(f"Failed patching {fp.rel_path}: {e}")

        return PatchResult(
            success=len(errors) == 0,
            files_patched=files_patched,
            total_issues_resolved=issues_resolved,
            errors=errors,
        )
