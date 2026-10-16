"""Tests for drift and inconsistency detector."""

from pathlib import Path
from src.analyzers.drift_detector import DriftDetector
from src.analyzers.doc_parser import MarkdownDocParser
from src.models.symbols import SymbolTable
from src.models.drift import DriftType


def test_drift_detector_sample_repo(sample_repo_path: Path, symbol_table: SymbolTable):
    parser = MarkdownDocParser()
    readme = parser.parse_file(sample_repo_path / "README.md", sample_repo_path)
    api_doc = parser.parse_file(sample_repo_path / "docs" / "api.md", sample_repo_path)

    detector = DriftDetector(symbol_table)
    issues = detector.detect_drift([readme, api_doc])

    assert len(issues) >= 3

    drift_types = [iss.drift_type for iss in issues]

    # Verify all major drift categories were detected:
    assert DriftType.OBSOLETE_PARAMETER in drift_types
    assert DriftType.MISSING_PARAMETER in drift_types
    assert DriftType.DELETED_SYMBOL in drift_types

    # Verify specific issues
    obs_params = [iss for iss in issues if iss.drift_type == DriftType.OBSOLETE_PARAMETER]
    assert any("verify_ssl" in iss.parameter_name for iss in obs_params if iss.parameter_name)

    del_syms = [iss for iss in issues if iss.drift_type == DriftType.DELETED_SYMBOL]
    assert any("purge_cache" in iss.symbol_name for iss in del_syms)
