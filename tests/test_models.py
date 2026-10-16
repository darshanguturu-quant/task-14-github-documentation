"""Tests for domain models and data schemas."""

import pytest
from src.models.symbols import ParameterInfo, FunctionSymbol, ClassSymbol, SymbolTable
from src.models.drift import DriftType, DocIssue
from src.models.patch import PatchChunk, FilePatch, PatchResult
from src.models.search import DocSearchMatch, DocSearchResult


def test_parameter_info_model():
    p = ParameterInfo(name="timeout", type_hint="float", default_val="30.0", is_optional=True)
    assert p.name == "timeout"
    assert p.default_val == "30.0"
    assert p.is_optional is True


def test_symbol_table_lookup():
    fn = FunctionSymbol(
        name="request",
        qualified_name="client.request",
        file_path="src/client.py",
        line_no=10,
        signature_str="def request(method: str, url: str)",
        parameters=[ParameterInfo(name="method"), ParameterInfo(name="url")],
    )
    tbl = SymbolTable(functions={"client.request": fn, "request": fn})
    assert tbl.lookup_symbol("request") == fn
    assert tbl.lookup_symbol("client.request") == fn
    assert tbl.lookup_symbol("non_existent") is None


def test_doc_issue_model():
    issue = DocIssue(
        issue_id="iss_1",
        file_path="/repo/README.md",
        rel_path="README.md",
        line_start=15,
        line_end=20,
        drift_type=DriftType.MISSING_PARAMETER,
        severity="ERROR",
        symbol_name="request",
        parameter_name="max_retries",
        description="Missing parameter max_retries",
        current_text="",
    )
    assert issue.drift_type == DriftType.MISSING_PARAMETER
    assert issue.severity == "ERROR"
