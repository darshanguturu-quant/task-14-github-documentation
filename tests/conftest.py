"""Pytest fixtures for GitHub Documentation Agent tests."""

import shutil
from pathlib import Path
import pytest
from src.config import DATA_DIR
from src.analyzers.code_ast import CodeASTAnalyzer
from src.analyzers.doc_parser import MarkdownDocParser
from src.models.symbols import SymbolTable
from src.models.doc_elements import ParsedDocument


@pytest.fixture
def sample_repo_path() -> Path:
    """Path to the built-in sample popular repository."""
    return DATA_DIR / "sample_popular_repo"


@pytest.fixture
def temp_repo_copy(tmp_path: Path, sample_repo_path: Path) -> Path:
    """Isolated copy of sample repo for destructive/patching tests."""
    dest = tmp_path / "repo_copy"
    shutil.copytree(sample_repo_path, dest)
    return dest


@pytest.fixture
def symbol_table(sample_repo_path: Path) -> SymbolTable:
    """Discovered AST symbol table of sample repo."""
    analyzer = CodeASTAnalyzer(sample_repo_path)
    return analyzer.analyze_repository()


@pytest.fixture
def parsed_readme(sample_repo_path: Path) -> ParsedDocument:
    """Parsed README.md of sample repo."""
    parser = MarkdownDocParser()
    return parser.parse_file(sample_repo_path / "README.md", sample_repo_path)
