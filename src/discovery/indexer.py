"""Hierarchical documentation indexer for developer discovery."""

import re
from typing import Dict, List, Set
from src.models.doc_elements import ParsedDocument, DocSection
from src.models.search import DocSearchMatch


class IndexedSection:
    """An indexed unit of documentation for fast retrieval."""
    def __init__(
        self,
        file_path: str,
        rel_path: str,
        section_title: str,
        start_line: int,
        end_line: int,
        content: str,
        symbols: List[str],
        tokens: Set[str],
    ):
        self.file_path = file_path
        self.rel_path = rel_path
        self.section_title = section_title
        self.start_line = start_line
        self.end_line = end_line
        self.content = content
        self.symbols = symbols
        self.tokens = tokens


class DocIndexer:
    """Builds multi-attribute inverted search index across documentation files."""

    TOKEN_CLEAN = re.compile(r"[^a-zA-Z0-9_\-\.]")

    def __init__(self):
        self.sections: List[IndexedSection] = []
        self.inverted_index: Dict[str, List[int]] = {}

    def index_documents(self, docs: List[ParsedDocument]) -> None:
        """Index all parsed markdown documentation files."""
        self.sections.clear()
        self.inverted_index.clear()

        for doc in docs:
            for sec in doc.sections:
                # Discover symbols in section title or tables
                symbols = []
                table_texts = []
                for tbl in sec.tables:
                    if tbl.associated_symbol:
                        symbols.append(tbl.associated_symbol)
                    table_texts.extend(tbl.headers)
                    for r in tbl.rows:
                        table_texts.extend(r)

                # Tokenize title, content, symbols, and table texts
                text_corpus = f"{sec.title} {sec.content} {' '.join(symbols)} {' '.join(table_texts)}"
                tokens = self._tokenize(text_corpus)

                idx = len(self.sections)
                indexed_sec = IndexedSection(
                    file_path=doc.file_path,
                    rel_path=doc.rel_path,
                    section_title=sec.title,
                    start_line=sec.start_line,
                    end_line=sec.end_line,
                    content=sec.content,
                    symbols=symbols,
                    tokens=tokens,
                )
                self.sections.append(indexed_sec)

                for t in tokens:
                    self.inverted_index.setdefault(t, []).append(idx)

    def _tokenize(self, text: str) -> Set[str]:
        words = self.TOKEN_CLEAN.sub(" ", text.lower()).split()
        return {w for w in words if len(w) > 1}
