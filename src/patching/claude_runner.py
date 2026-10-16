"""Thin LLM reasoning runner for narrative documentation refinement via claude -p."""

import shutil
import subprocess
from typing import Optional


class ClaudeDocRunner:
    """Invokes claude -p for optional narrative explanation refinement with fallback."""

    def __init__(self):
        self.is_available = shutil.which("claude") is not None

    def refine_explanation(self, symbol_name: str, param_name: str, code_doc: Optional[str] = None) -> str:
        """Generate a concise, accurate parameter description."""
        fallback = f"Configures {param_name} option for {symbol_name}."
        if code_doc:
            fallback = f"{code_doc.strip().splitlines()[0]}"

        if not self.is_available:
            return fallback

        prompt = (
            f"Write a one-sentence technical documentation description for parameter '{param_name}' "
            f"in function '{symbol_name}'. Code docstring context: {code_doc or 'None'}. "
            f"Keep it concise, direct, under 15 words."
        )
        try:
            res = subprocess.run(
                ["claude", "-p", prompt],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
            if res.returncode == 0 and res.stdout.strip():
                return res.stdout.strip()
        except Exception:
            pass

        return fallback
