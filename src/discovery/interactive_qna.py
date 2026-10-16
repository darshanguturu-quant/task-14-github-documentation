"""Grounded Q&A assistant for developer documentation."""

from typing import Any, Dict, Optional
from src.discovery.search_engine import DocSearchEngine
from src.models.symbols import SymbolTable


class DocQnAAgent:
    """Answers developer technical questions with grounded citations and code examples."""

    def __init__(self, search_engine: DocSearchEngine, symbols: SymbolTable):
        self.search_engine = search_engine
        self.symbols = symbols

    def answer_question(self, question: str) -> Dict[str, Any]:
        """Produce an answer grounded strictly in verified documentation and AST symbols."""
        search_res = self.search_engine.search(question, top_k=2)

        if not search_res.matches:
            return {
                "question": question,
                "found": False,
                "answer": "No relevant documentation section found matching this query in the repository.",
                "citations": [],
                "code_snippet": None,
            }

        top_match = search_res.matches[0]
        citation = f"{top_match.rel_path}#L{top_match.start_line}-L{top_match.end_line}"

        # Check if query matches a known function in SymbolTable
        matched_fn = None
        for token in top_match.matched_tokens:
            fn = self.symbols.lookup_symbol(token)
            if fn:
                matched_fn = fn
                break

        if matched_fn:
            param_list = [f"`{p.name}` ({p.type_hint or 'Any'})" for p in matched_fn.parameters if p.name not in {"self", "cls"}]
            answer = (
                f"Refer to **{top_match.section_title}** in `{top_match.rel_path}`.\n"
                f"Function `{matched_fn.name}` signature: `{matched_fn.signature_str}`.\n"
                f"Accepted parameters: {', '.join(param_list) if param_list else 'None'}."
            )
            code_snippet = f"from {matched_fn.file_path.replace('/', '.').replace('.py', '')} import {matched_fn.name}\n\n# Verified API Call\nresult = {matched_fn.name}(...)"
        else:
            answer = (
                f"According to **{top_match.section_title}** in `{top_match.rel_path}`:\n"
                f"> {top_match.snippet}"
            )
            code_snippet = None

        return {
            "question": question,
            "found": True,
            "answer": answer,
            "citation": citation,
            "section_title": top_match.section_title,
            "relevance_score": top_match.relevance_score,
            "code_snippet": code_snippet,
        }
