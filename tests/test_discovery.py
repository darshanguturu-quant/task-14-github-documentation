"""Tests for documentation discovery, search, and developer Q&A."""

from pathlib import Path
from src.analyzers.doc_parser import MarkdownDocParser
from src.discovery.indexer import DocIndexer
from src.discovery.search_engine import DocSearchEngine
from src.discovery.interactive_qna import DocQnAAgent
from src.models.symbols import SymbolTable


def test_discovery_and_search(sample_repo_path: Path, symbol_table: SymbolTable):
    parser = MarkdownDocParser()
    readme = parser.parse_file(sample_repo_path / "README.md", sample_repo_path)
    api_doc = parser.parse_file(sample_repo_path / "docs" / "api.md", sample_repo_path)

    indexer = DocIndexer()
    indexer.index_documents([readme, api_doc])

    assert len(indexer.sections) >= 2
    assert len(indexer.inverted_index) > 5

    searcher = DocSearchEngine(indexer)

    # Search for "request"
    res1 = searcher.search("request")
    assert res1.total_matches > 0
    assert any("request" in m.section_title.lower() for m in res1.matches)

    # Search for "timeout"
    res2 = searcher.search("timeout")
    assert res2.total_matches > 0

    # Test Q&A Agent
    qna = DocQnAAgent(searcher, symbol_table)
    ans = qna.answer_question("How do I use the request method?")
    assert ans["found"] is True
    assert "request" in ans["citation"].lower() or "readme" in ans["citation"].lower() or "api.md" in ans["citation"].lower()
    assert ans["answer"] != ""
