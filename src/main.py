"""CLI interface for GitHub Documentation Agent & Discovery Engine."""

import os
import sys
from pathlib import Path
from typing import List, Optional
import typer
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

# Ensure project root is in sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import DATA_DIR, DOC_EXTENSIONS, IGNORE_DIRS
from src.guardrails.path_guard import PathGuard
from src.guardrails.hitl_gate import HITLGate
from src.analyzers.code_ast import CodeASTAnalyzer
from src.analyzers.doc_parser import MarkdownDocParser
from src.analyzers.drift_detector import DriftDetector
from src.patching.synthesizer import PatchSynthesizer
from src.patching.diff_applier import DiffApplier
from src.discovery.indexer import DocIndexer
from src.discovery.search_engine import DocSearchEngine
from src.discovery.interactive_qna import DocQnAAgent
from src.models.doc_elements import ParsedDocument

app = typer.Typer(
    help="GitHub Documentation Agent: Detect outdated docs, synthesize surgical diffs, and discover knowledge.",
    add_completion=False,
)
console = Console()


def _ensure_utf8_terminal() -> None:
    """Ensure safe UTF-8 encoding on Windows terminal streams."""
    if sys.platform == "win32":
        try:
            if hasattr(sys.stdout, "reconfigure"):
                sys.stdout.reconfigure(encoding="utf-8", errors="replace")
            if hasattr(sys.stderr, "reconfigure"):
                sys.stderr.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def _collect_and_parse_docs(repo_root: Path) -> List[ParsedDocument]:
    """Discover and parse all markdown documentation files in repository."""
    parser = MarkdownDocParser()
    parsed_docs: List[ParsedDocument] = []
    for root, dirs, files in os.walk(repo_root):
        dirs[:] = [d for d in dirs if d not in IGNORE_DIRS and not d.startswith(".")]
        for file in files:
            fpath = Path(root) / file
            if fpath.suffix in DOC_EXTENSIONS:
                try:
                    pdoc = parser.parse_file(fpath, repo_root)
                    parsed_docs.append(pdoc)
                except Exception:
                    pass
    return parsed_docs


@app.command()
def scan(
    repo: str = typer.Option(str(DATA_DIR / "sample_popular_repo"), "--repo", "-r", help="Path to software repository"),
):
    """Scan repository for documentation drift against code AST."""
    _ensure_utf8_terminal()
    repo_root = Path(repo).resolve()
    path_guard = PathGuard(repo_root)

    console.print(Panel.fit(
        f"[bold blue]GitHub Documentation Agent - Drift Scan[/bold blue]\n"
        f"Repository: [cyan]{repo_root}[/cyan]",
        border_style="blue",
    ))

    # 1. Analyze Code AST
    ast_analyzer = CodeASTAnalyzer(repo_root)
    symbols = ast_analyzer.analyze_repository()
    console.print(f"[green][OK][/green] Analyzed codebase: discovered {len(symbols.functions)} functions and {len(symbols.classes)} classes.")

    # 2. Parse Documentation
    docs = _collect_and_parse_docs(repo_root)
    console.print(f"[green][OK][/green] Parsed documentation: found {len(docs)} markdown files.")

    # 3. Detect Drift
    detector = DriftDetector(symbols)
    issues = detector.detect_drift(docs)

    if not issues:
        console.print("\n[bold green][PASS] Zero documentation drift detected! Documentation is 100% in sync with code.[/bold green]\n")
        return

    # Display Issues Table
    table = Table(title=f"Detected Documentation Inconsistencies ({len(issues)} issues)", border_style="yellow")
    table.add_column("Severity", style="bold", width=9)
    table.add_column("Category", style="cyan", width=20)
    table.add_column("File & Line", style="white", width=24)
    table.add_column("Symbol", style="bold white", width=14)
    table.add_column("Description", style="dim")

    for iss in issues:
        sev_color = "red" if iss.severity == "ERROR" else "yellow"
        table.add_row(
            f"[{sev_color}]{iss.severity}[/{sev_color}]",
            iss.drift_type.value,
            f"{iss.rel_path}#L{iss.line_start}",
            iss.symbol_name,
            iss.description,
        )

    console.print(table)
    console.print(f"\n[dim]Run 'python src/main.py diff --repo \"{repo}\"' to preview surgical patches.[/dim]\n")


@app.command()
def diff(
    repo: str = typer.Option(str(DATA_DIR / "sample_popular_repo"), "--repo", "-r", help="Path to software repository"),
):
    """Generate and display proposed surgical unified diffs for documentation drift."""
    _ensure_utf8_terminal()
    repo_root = Path(repo).resolve()

    ast_analyzer = CodeASTAnalyzer(repo_root)
    symbols = ast_analyzer.analyze_repository()
    docs = _collect_and_parse_docs(repo_root)
    docs_by_path = {d.file_path: d for d in docs}

    detector = DriftDetector(symbols)
    issues = detector.detect_drift(docs)

    synthesizer = PatchSynthesizer(symbols)
    patches = synthesizer.synthesize_patches(issues, docs_by_path)

    HITLGate.review_and_gate(patches, confirmed=False)


@app.command()
def apply(
    repo: str = typer.Option(str(DATA_DIR / "sample_popular_repo"), "--repo", "-r", help="Path to software repository"),
    apply_flag: bool = typer.Option(False, "--apply", help="Confirm and apply verified patches to files"),
):
    """Apply verified surgical patches to documentation files (requires --apply)."""
    _ensure_utf8_terminal()
    repo_root = Path(repo).resolve()
    path_guard = PathGuard(repo_root)

    ast_analyzer = CodeASTAnalyzer(repo_root)
    symbols = ast_analyzer.analyze_repository()
    docs = _collect_and_parse_docs(repo_root)
    docs_by_path = {d.file_path: d for d in docs}

    detector = DriftDetector(symbols)
    issues = detector.detect_drift(docs)

    synthesizer = PatchSynthesizer(symbols)
    patches = synthesizer.synthesize_patches(issues, docs_by_path)

    if not HITLGate.review_and_gate(patches, confirmed=apply_flag):
        raise typer.Exit(code=0)

    applier = DiffApplier(path_guard)
    result = applier.apply_patches(patches)

    if result.success:
        console.print(f"\n[bold green][SUCCESS][/bold green] Applied surgical documentation patches to {len(result.files_patched)} files:")
        for f in result.files_patched:
            console.print(f"  [green][OK][/green] Patched: [bold]{f}[/bold]")
        console.print(f"Total inconsistencies resolved: [bold cyan]{result.total_issues_resolved}[/bold cyan]\n")
    else:
        console.print(f"\n[bold red][FAIL][/bold red] Patching encountered errors:")
        for err in result.errors:
            console.print(f"  [red]- {err}[/red]")
        raise typer.Exit(code=1)


@app.command()
def search(
    query: str = typer.Option(..., "--query", "-q", help="Search query (e.g., 'timeout', 'request', 'session')"),
    repo: str = typer.Option(str(DATA_DIR / "sample_popular_repo"), "--repo", "-r", help="Path to software repository"),
    top_k: int = typer.Option(3, "--top-k", "-k", help="Max search results"),
):
    """Search repository documentation by symbol, parameter, or concept."""
    _ensure_utf8_terminal()
    repo_root = Path(repo).resolve()
    docs = _collect_and_parse_docs(repo_root)

    indexer = DocIndexer()
    indexer.index_documents(docs)

    searcher = DocSearchEngine(indexer)
    res = searcher.search(query, top_k=top_k)

    console.print(f"\n[bold blue]Documentation Search Results[/bold blue] for '[cyan]{query}[/cyan]' ({res.total_matches} matches):\n")

    if not res.matches:
        console.print("[dim]No matching documentation sections found.[/dim]")
        return

    table = Table(border_style="blue")
    table.add_column("Rank", style="dim", width=6)
    table.add_column("Section Title", style="bold white", width=28)
    table.add_column("Location", style="cyan", width=26)
    table.add_column("Score", style="green", width=8)
    table.add_column("Matched Snippet", style="dim")

    for i, m in enumerate(res.matches):
        table.add_row(
            f"#{i+1}",
            m.section_title,
            f"{m.rel_path}#L{m.start_line}-L{m.end_line}",
            f"{m.relevance_score:.1f}",
            m.snippet,
        )

    console.print(table)


@app.command()
def ask(
    question: str = typer.Option(..., "--question", "-q", help="Developer question about the codebase/API"),
    repo: str = typer.Option(str(DATA_DIR / "sample_popular_repo"), "--repo", "-r", help="Path to software repository"),
):
    """Answer developer questions using grounded documentation citations and code AST."""
    _ensure_utf8_terminal()
    repo_root = Path(repo).resolve()
    ast_analyzer = CodeASTAnalyzer(repo_root)
    symbols = ast_analyzer.analyze_repository()

    docs = _collect_and_parse_docs(repo_root)
    indexer = DocIndexer()
    indexer.index_documents(docs)

    searcher = DocSearchEngine(indexer)
    qna = DocQnAAgent(searcher, symbols)

    response = qna.answer_question(question)

    console.print(Panel.fit(
        f"[bold blue]Q&A Assistant Query:[/bold blue] [cyan]{question}[/cyan]\n"
        f"[bold]Citation:[/bold] [yellow]{response['citation']}[/yellow]\n\n"
        f"{response['answer']}"
        + (f"\n\n[bold green]Verified Runnable Snippet:[/bold green]\n```python\n{response['code_snippet']}\n```" if response['code_snippet'] else ""),
        border_style="green" if response["found"] else "red",
    ))


@app.command()
def demo():
    """Run complete end-to-end demonstration on popular sample repository."""
    import shutil
    import tempfile

    _ensure_utf8_terminal()
    console.print("[bold cyan]Running Full GitHub Documentation Agent Demonstration[/bold cyan]...\n")

    sample_source = DATA_DIR / "sample_popular_repo"

    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp_repo = Path(tmp_dir) / "sample_popular_repo"
        shutil.copytree(sample_source, tmp_repo)

        # Step 1: Scan for drift
        console.print("[bold yellow]Step 1: Scanning repository for documentation drift...[/bold yellow]")
        scan(repo=str(tmp_repo))

        # Step 2: Show unified diffs
        console.print("\n[bold yellow]Step 2: Synthesizing verified surgical patches...[/bold yellow]")
        diff(repo=str(tmp_repo))

        # Step 3: Apply patches
        console.print("\n[bold yellow]Step 3: Applying verified patches with HITL approval...[/bold yellow]")
        apply(repo=str(tmp_repo), apply_flag=True)

        # Step 4: Verify drift is resolved
        console.print("\n[bold yellow]Step 4: Re-scanning repository to verify resolved drift...[/bold yellow]")
        scan(repo=str(tmp_repo))

        # Step 5: Test Documentation Discovery & Search
        console.print("\n[bold yellow]Step 5: Testing Documentation Discovery & Search...[/bold yellow]")
        search(query="request timeout headers", repo=str(tmp_repo), top_k=2)

        # Step 6: Test Grounded Developer Q&A
        console.print("\n[bold yellow]Step 6: Testing Grounded Developer Q&A Assistant...[/bold yellow]")
        ask(question="How do I use the request function?", repo=str(tmp_repo))


def main():
    _ensure_utf8_terminal()
    app()


if __name__ == "__main__":
    main()
