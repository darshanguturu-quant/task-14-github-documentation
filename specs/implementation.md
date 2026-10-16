# Detailed Implementation Blueprint
## Task 14: GitHub Documentation Agent & Discovery Engine

---

## 1. Directory & File Organization

```
task-14-github-documentation/
├── README.md
├── requirements.txt
├── run.yaml
├── specs/
│   ├── prd.md
│   ├── tech-stack.md
│   ├── architecture.md
│   ├── rules.md
│   ├── implementation.md
│   └── progress.md
├── docs/
│   └── README.md
├── data/
│   └── sample_popular_repo/
│       ├── README.md
│       ├── docs/
│       │   ├── api.md
│       │   └── quickstart.md
│       └── src/
│           ├── __init__.py
│           ├── client.py
│           └── session.py
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── main.py
│   ├── models/
│   │   ├── __init__.py
│   │   ├── symbols.py
│   │   ├── doc_elements.py
│   │   ├── drift.py
│   │   ├── patch.py
│   │   └── search.py
│   ├── guardrails/
│   │   ├── __init__.py
│   │   ├── path_guard.py
│   │   ├── ast_validator.py
│   │   └── hitl_gate.py
│   ├── analyzers/
│   │   ├── __init__.py
│   │   ├── code_ast.py
│   │   ├── doc_parser.py
│   │   └── drift_detector.py
│   ├── patching/
│   │   ├── __init__.py
│   │   ├── synthesizer.py
│   │   ├── diff_applier.py
│   │   └── claude_runner.py
│   └── discovery/
│       ├── __init__.py
│       ├── indexer.py
│       ├── search_engine.py
│       └── interactive_qna.py
└── tests/
    ├── __init__.py
    ├── conftest.py
    ├── test_models.py
    ├── test_code_ast.py
    ├── test_doc_parser.py
    ├── test_drift_detector.py
    ├── test_guardrails.py
    ├── test_patching.py
    ├── test_discovery.py
    └── test_cli.py
```

---

## 2. Component Implementation Details

### 2.1 Domain Models (`src/models/`)
- `symbols.py`: Pydantic models for `ParameterInfo` (name, type_hint, default_val, is_kwarg), `FunctionSymbol` (name, module, signature, parameters, docstring, line_no), `ClassSymbol`, `SymbolTable`.
- `doc_elements.py`: `DocSection`, `DocCodeBlock` (language, code, start_line, end_line), `DocTable` (headers, rows, start_line, end_line), `ParsedDocument`.
- `drift.py`: `DriftType` (Enum: `MISSING_PARAMETER`, `OBSOLETE_PARAMETER`, `BROKEN_EXAMPLE`, `DELETED_SYMBOL`, `CLI_DRIFT`), `DocIssue` (file_path, line_start, line_end, drift_type, severity, symbol_name, current_text, suggested_text, description).
- `patch.py`: `PatchChunk` (file_path, start_line, end_line, original_text, replacement_text), `FilePatch` (file_path, diff_unified, chunks), `PatchResult`.
- `search.py`: `DocSearchMatch` (file_path, section_title, start_line, end_line, matched_text, score), `DocSearchResult`.

### 2.2 Guardrails (`src/guardrails/`)
- `path_guard.py`: Validates that all read/write paths are strictly contained within `repo_root`. Prevents path traversal (`../`).
- `ast_validator.py`: Parses Python code blocks using `ast.parse()`; verifies all updated code examples are syntactically valid and refer to genuine symbols.
- `hitl_gate.py`: Human-in-the-Loop review gate blocking disk writes unless `--apply` or `--confirm` is provided.

### 2.3 Analyzers (`src/analyzers/`)
- `code_ast.py`: Static AST visitor collecting classes, functions, arguments, type hints, and docstrings.
- `doc_parser.py`: Robust Markdown parser identifying code blocks, parameter description tables, and section hierarchies with line tracking.
- `drift_detector.py`: Cross-referencer computing documentation drift between `SymbolTable` and `ParsedDocument`.

### 2.4 Patching Engine (`src/patching/`)
- `synthesizer.py`: Creates surgical replacements for drifted tables and code blocks, producing unified diffs via `difflib.unified_diff`.
- `diff_applier.py`: Applies replacement chunks atomically to files on disk upon HITL confirmation.
- `claude_runner.py`: Optional thin LLM layer for prose improvement, backed by deterministic template generation.

### 2.5 Discovery & Search (`src/discovery/`)
- `indexer.py`: Generates document search index over headings, symbols, and snippets.
- `search_engine.py`: High-performance multi-term search scoring matches by symbol relevance and section titles.
- `interactive_qna.py`: Returns direct, grounded answers citing file paths and line ranges.

### 2.6 CLI Commands (`src/main.py`)
- `scan`: Scans repo, prints detected documentation drift issues.
- `diff`: Generates and displays colorized unified diff proposals.
- `apply`: Applies verified surgical patches (requires `--apply`).
- `search`: Searches documentation by symbol or topic.
- `ask`: Answers questions using grounded documentation index.
- `demo`: Runs end-to-end demonstration on `sample_popular_repo`.
