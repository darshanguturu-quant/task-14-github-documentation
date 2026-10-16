"""Documentation search engine for instant developer query resolution."""

import re
from typing import List, Tuple
from src.discovery.indexer import DocIndexer, IndexedSection
from src.models.search import DocSearchMatch, DocSearchResult


class DocSearchEngine:
    """Retrieves ranked documentation sections with line coordinates and matched snippets."""

    def __init__(self, indexer: DocIndexer):
        self.indexer = indexer

    def search(self, query: str, top_k: int = 5) -> DocSearchResult:
        """Search indexed documentation for relevant sections."""
        clean_query = query.strip().lower()
        if not clean_query:
            return DocSearchResult(query=query, total_matches=0, matches=[])

        tokens = re.sub(r"[^a-zA-Z0-9_\-\.]", " ", clean_query).split()
        if not tokens:
            return DocSearchResult(query=query, total_matches=0, matches=[])

        section_scores: List[Tuple[int, float, List[str]]] = []

        for idx, sec in enumerate(self.indexer.sections):
            score = 0.0
            matched: List[str] = []
            title_lower = sec.section_title.lower()
            content_lower = sec.content.lower()

            for t in tokens:
                # 1. Exact symbol match
                for sym in sec.symbols:
                    if t == sym.lower() or t in sym.lower():
                        score += 5.0
                        matched.append(sym)
                # 2. Section title match
                if t in title_lower:
                    score += 3.5
                    matched.append(t)
                # 3. Content hit
                if t in sec.tokens:
                    score += 1.0
                    matched.append(t)

            if score > 0.0:
                section_scores.append((idx, score, matched))

        section_scores.sort(key=lambda x: x[1], reverse=True)

        matches: List[DocSearchMatch] = []
        for idx, score, m_tokens in section_scores[:top_k]:
            sec = self.indexer.sections[idx]
            snippet = self._make_snippet(sec.content, tokens)
            matches.append(DocSearchMatch(
                file_path=sec.file_path,
                rel_path=sec.rel_path,
                section_title=sec.section_title,
                start_line=sec.start_line,
                end_line=sec.end_line,
                snippet=snippet,
                relevance_score=round(score, 2),
                matched_tokens=list(set(m_tokens)),
            ))

        return DocSearchResult(
            query=query,
            total_matches=len(matches),
            matches=matches,
        )

    def _make_snippet(self, content: str, query_tokens: List[str], max_len: int = 180) -> str:
        """Extract a readable snippet around the first matching query token."""
        lines = [ln.strip() for ln in content.splitlines() if ln.strip()]
        for line in lines:
            line_lower = line.lower()
            if any(t in line_lower for t in query_tokens):
                return line[:max_len] + ("..." if len(line) > max_len else "")
        if lines:
            return lines[0][:max_len] + ("..." if len(lines[0]) > max_len else "")
        return ""
