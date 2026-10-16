"""Tests for guardrails: PathGuard, ASTValidator, and HITLGate."""

import pytest
from pathlib import Path
from src.guardrails.path_guard import PathGuard
from src.guardrails.ast_validator import ASTValidator
from src.guardrails.hitl_gate import HITLGate
from src.models.symbols import SymbolTable
from src.models.patch import FilePatch, PatchChunk


def test_path_guard_safe(tmp_path: Path):
    guard = PathGuard(tmp_path)
    safe_file = guard.safe_resolve("README.md")
    assert safe_file == tmp_path / "README.md"


def test_path_guard_traversal(tmp_path: Path):
    guard = PathGuard(tmp_path)
    with pytest.raises(PermissionError):
        guard.safe_resolve("../../etc/passwd")


def test_ast_validator_syntax():
    valid, err = ASTValidator.validate_syntax("def add(a: int, b: int) -> int:\n    return a + b\n")
    assert valid is True
    assert err is None

    invalid, err = ASTValidator.validate_syntax("def broken(\n")
    assert invalid is False
    assert err is not None


def test_hitl_gate_blocks_without_confirmation():
    patch = FilePatch(
        file_path="README.md",
        rel_path="README.md",
        unified_diff="--- a/README.md\n+++ b/README.md\n@@ -1 +1 @@\n-old\n+new",
        chunks=[],
    )
    # Without confirmed flag, HITLGate returns False
    res = HITLGate.review_and_gate([patch], confirmed=False)
    assert res is False

    # With confirmed flag, HITLGate returns True
    res_confirmed = HITLGate.review_and_gate([patch], confirmed=True)
    assert res_confirmed is True
