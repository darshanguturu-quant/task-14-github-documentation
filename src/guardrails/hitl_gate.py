"""Human-in-the-Loop review and approval gate for documentation patching."""

from typing import List
from rich.console import Console
from rich.panel import Panel
from rich.syntax import Syntax
from src.models.patch import FilePatch

console = Console()


class HITLGate:
    """Blocks write modifications to documentation files without explicit human confirmation."""

    @staticmethod
    def review_and_gate(patches: List[FilePatch], confirmed: bool = False) -> bool:
        """Display proposed diffs and enforce execution confirmation gate."""
        if not patches:
            console.print("[dim]No documentation patches required. Everything is up to date.[/dim]")
            return False

        console.print(Panel.fit(
            f"[bold yellow]HUMAN-IN-THE-LOOP REVIEW GATE[/bold yellow]\n"
            f"Proposed Changes: [bold cyan]{len(patches)} file(s)[/bold cyan] with documentation drift.",
            border_style="yellow",
        ))

        # Print colorized unified diffs
        for fp in patches:
            console.print(f"\n[bold underline cyan]{fp.rel_path}[/bold underline cyan]:")
            syntax = Syntax(fp.unified_diff, "diff", theme="monokai", line_numbers=True)
            console.print(syntax)

        if not confirmed:
            console.print(Panel(
                "[bold red][STAGING MODE - DISK MODIFICATION BLOCKED][/bold red]\n"
                "To apply these verified surgical patches to your repository files, re-run with:\n"
                "  [bold green]python src/main.py apply --apply[/bold green]",
                border_style="red",
            ))
            return False

        console.print("[bold green][CONFIRMED][/bold green] Human confirmation granted. Applying surgical patches...")
        return True
