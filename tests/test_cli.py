"""Tests for Typer CLI commands."""

from pathlib import Path
from typer.testing import CliRunner
from src.main import app

runner = CliRunner()


def test_cli_help():
    result = runner.invoke(app, ["--help"])
    assert result.exit_code == 0
    assert "GitHub Documentation Agent" in result.output
    assert "scan" in result.output
    assert "diff" in result.output
    assert "apply" in result.output
    assert "search" in result.output
    assert "ask" in result.output
    assert "demo" in result.output


def test_cli_scan(sample_repo_path: Path):
    result = runner.invoke(app, ["scan", "--repo", str(sample_repo_path)])
    assert result.exit_code == 0
    assert "Detected Documentation Inconsistencies" in result.output
    assert "OBSOLETE_PARAMETER" in result.output or "MISSING_PARAMETER" in result.output


def test_cli_search(sample_repo_path: Path):
    result = runner.invoke(app, ["search", "--query", "request", "--repo", str(sample_repo_path)])
    assert result.exit_code == 0
    assert "Documentation Search Results" in result.output
