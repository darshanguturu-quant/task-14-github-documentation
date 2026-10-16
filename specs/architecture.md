# System Architecture & Workflow Pipeline
## Task 14: GitHub Documentation Agent & Discovery Engine

---

## 1. High-Level Architectural Flow

```
+-------------------------------------------------------------------------------+
|                             REASONING LAYER                                   |
|                                                                               |
|   +-----------------------+                    +--------------------------+   |
|   |   Code AST Analyzer   |                    |    Markdown Doc Parser   |   |
|   |  - Function Signatures|                    |  - API Headings & Tables |   |
|   |  - Classes & Defaults |                    |  - Embedded Code Blocks  |   |
|   +-----------+-----------+                    +------------+-------------+   |
|               |                                             |                 |
|               +---------------------+-----------------------+                 |
|                                     |                                         |
|                                     v                                         |
|                      +-----------------------------+                          |
|                      |   Drift & Inconsistency     |                          |
|                      |      Detection Engine       |                          |
|                      |  - Missing / Obsolete Args  |                          |
|                      |  - Broken Code Examples     |                          |
|                      |  - Deleted Symbol References|                          |
|                      +--------------+--------------+                          |
|                                     |                                         |
|                                     v                                         |
|                      +-----------------------------+                          |
|                      |   Surgical Patch Generator  |                          |
|                      |  - Deterministic AST Patcher|                          |
|                      |  - Optional `claude -p`     |                          |
|                      |  - Unified Diff Synthesis   |                          |
|                      +--------------+--------------+                          |
|                                     |                                         |
+-------------------------------------|-----------------------------------------+
                                      v
+-------------------------------------------------------------------------------+
|                                ACTION LAYER                                   |
|                                                                               |
|                      +-----------------------------+                          |
|                      |  Human-in-the-Loop Review   |                          |
|                      |   - Rich Colored Diff View  |                          |
|                      |   - Enforce `--apply` Gate  |                          |
|                      +--------------+--------------+                          |
|                                     |                                         |
|                                     v                                         |
|                      +-----------------------------+                          |
|                      |    Safe Diff Applier & Git  |                          |
|                      |   - Atomic File Updates     |                          |
|                      |   - Preserves Custom Prose  |                          |
|                      +--------------+--------------+                          |
|                                     |                                         |
|                 +-------------------+-------------------+                     |
|                 |                                       |                     |
|                 v                                       v                     |
|  +-----------------------------+         +-----------------------------+      |
|  |   Updated Documentation     |         |  Discovery & Search Engine  |      |
|  |  (100% Grounded in AST)     |         |  - Hierarchical Section Map |      |
|  +-----------------------------+         |  - Grounded Q&A Assistant   |      |
|                                          +-----------------------------+      |
+-------------------------------------------------------------------------------+
```

---

## 2. Subsystems & Module Breakdown

### 2.1 Static Code AST Analyzer (`src/analyzers/code_ast.py`)
- Scans all `.py` files in the repository.
- Parses AST without code execution using `ast.parse`.
- Extracts:
  - Function & method names, positional arguments, keyword arguments, default values, and type annotations.
  - Class definitions, docstrings, and public attributes.
  - CLI command declarations (`typer`, `click`, `argparse`).
- Builds a `SymbolTable` mapping fully-qualified symbol names to their signatures and source line numbers.

### 2.2 Markdown Document Parser (`src/analyzers/doc_parser.py`)
- Reads markdown files (`README.md`, `docs/**/*.md`).
- Parses structural document tree:
  - **Headings & Sections**: Tracks hierarchy and line boundaries.
  - **Embedded Code Blocks**: Extracts language tag, code content, line numbers, and referenced function calls.
  - **Parameter Tables**: Extracts parameter names, types, default values, and descriptions from markdown tables.
- Associates every extracted element with its exact starting and ending line number.

### 2.3 Drift & Inconsistency Detection Engine (`src/analyzers/drift_detector.py`)
- Cross-references the `SymbolTable` against parsed documentation elements:
  - **Missing Argument Drift**: A parameter exists in code AST with no default value or as a new option, but is omitted from documentation.
  - **Obsolete Argument Drift**: Documentation lists a parameter that was removed or renamed in code.
  - **Broken Example Drift**: Code examples in markdown fail `ast.parse` or call functions with invalid argument counts or names.
  - **Deleted Symbol Drift**: Documentation references a class or function that no longer exists in the codebase.
- Emits structured `DocIssue` objects with severity (`ERROR`, `WARNING`), drift category, and exact line coordinates.

### 2.4 Surgical Patch Synthesizer (`src/patching/synthesizer.py`)
- Generates precise, surgical unified diffs.
- Never rewrites unaffected sections; preserves original Markdown styling, comments, and structure.
- Validates that updated code examples pass `ast.parse()` (AST Validation Guardrail).
- Uses `claude -p` thin wrapper for narrative polish when available, backed by an instant deterministic AST template patcher.

### 2.5 Human-in-the-Loop Review Gate (`src/guardrails/hitl_gate.py`)
- Formats proposed patches using `rich.syntax.Syntax` as colorized unified diffs.
- Safety invariant: Prevents writing to disk unless `--apply` or `--confirm` is explicitly passed.

### 2.6 Documentation Discovery & Search Assistant (`src/discovery/`)
- **`indexer.py`**: Indexes markdown files into a multi-attribute document store (sections, code symbols, descriptions, parameter names).
- **`search_engine.py`**: Multi-token ranking engine returning exact section headings, line numbers, and snippets.
- **`interactive_qna.py`**: Answers developer questions with grounded citations and runnable code blocks.
