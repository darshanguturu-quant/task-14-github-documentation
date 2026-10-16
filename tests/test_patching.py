"""Tests for patch synthesis and atomic diff application."""

from pathlib import Path
from src.analyzers.drift_detector import DriftDetector
from src.analyzers.doc_parser import MarkdownDocParser
from src.patching.synthesizer import PatchSynthesizer
from src.patching.diff_applier import DiffApplier
from src.guardrails.path_guard import PathGuard
from src.models.symbols import SymbolTable


def test_patch_synthesizer_and_applier(temp_repo_copy: Path, symbol_table: SymbolTable):
    parser = MarkdownDocParser()
    readme_path = temp_repo_copy / "README.md"
    readme_doc = parser.parse_file(readme_path, temp_repo_copy)

    detector = DriftDetector(symbol_table)
    issues = detector.detect_drift([readme_doc])
    assert len(issues) > 0

    synthesizer = PatchSynthesizer(symbol_table)
    patches = synthesizer.synthesize_patches(issues, {readme_doc.file_path: readme_doc})

    assert len(patches) > 0
    patch = patches[0]
    assert patch.unified_diff.strip() != ""
    assert "--- a/README.md" in patch.unified_diff
    assert "+++ b/README.md" in patch.unified_diff

    # Apply patch
    path_guard = PathGuard(temp_repo_copy)
    applier = DiffApplier(path_guard)
    result = applier.apply_patches(patches)

    assert result.success is True
    assert "README.md" in result.files_patched
    assert result.total_issues_resolved > 0

    # Re-parse patched file and ensure issues are resolved or reduced
    reparsed = parser.parse_file(readme_path, temp_repo_copy)
    new_issues = detector.detect_drift([reparsed])
    assert len(new_issues) < len(issues)
