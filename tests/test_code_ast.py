"""Tests for static code AST analyzer."""

from pathlib import Path
from src.analyzers.code_ast import CodeASTAnalyzer
from src.models.symbols import SymbolTable


def test_code_ast_sample_repo(sample_repo_path: Path):
    analyzer = CodeASTAnalyzer(sample_repo_path)
    symbols = analyzer.analyze_repository()

    assert "request" in symbols.functions
    assert "get" in symbols.functions
    assert "Session" in symbols.classes
    assert "Response" in symbols.classes

    req_fn = symbols.functions["request"]
    assert req_fn.name == "request"
    params = [p.name for p in req_fn.parameters]
    assert "method" in params
    assert "url" in params
    assert "timeout" in params
    assert "max_retries" in params

    # Verify types and defaults
    timeout_param = next(p for p in req_fn.parameters if p.name == "timeout")
    assert timeout_param.type_hint == "float"
    assert timeout_param.default_val == "30.0"

    retries_param = next(p for p in req_fn.parameters if p.name == "max_retries")
    assert retries_param.type_hint == "int"
    assert retries_param.default_val == "3"
