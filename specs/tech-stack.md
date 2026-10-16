# Technology Stack & Technical Decisions
## Task 14: GitHub Documentation Agent & Discovery Engine

---

## 1. Selected Technologies & Rationale

| Layer | Component | Selected Technology | Rationale & Tradeoffs |
| :--- | :--- | :--- | :--- |
| **Language Runtime** | Python 3.12 | Python 3.12 64-bit | Native typing, modern AST features (`ast.unparse`), robust regex and diffing. |
| **Code AST Analysis** | Static Code Parser | Python built-in `ast` | Deterministic parsing of classes, methods, signatures, parameters, type annotations, and docstrings without runtime execution or security risks. |
| **Markdown Processing** | Document Parser | Custom Structured AST Parser | Parses markdown into sections, headings, code blocks, and tables while tracking exact line numbers for surgical patch generation. |
| **Diff Generation** | Patch Engine | Python `difflib` | Standard unified diff generation (`difflib.unified_diff`) compatible with git patch tools and reviewer workflows. |
| **Reasoning Layer** | Narrative Synthesizer | `claude -p` Thin Wrapper | Synthesizes natural explanatory documentation prose. Includes deterministic offline fallback ensuring zero downtime when offline. |
| **Schema Validation** | Data Contracts | **Pydantic v2** | Strict validation for symbols, drift issues, patch proposals, and search results. |
| **CLI & User Interface** | Command Line Tool | **Typer** + **Rich** | Clean commands (`scan`, `diff`, `apply`, `search`, `ask`, `demo`), rich colored diff previews, and tables. |
| **Testing & Evaluation** | Test Framework | **Pytest** + **Pytest-Cov** | Fast, comprehensive unit and benchmark tests verifying drift detection recall, patch validity, and search accuracy. |

---

## 2. Dependency Specification (`requirements.txt`)

```text
pydantic>=2.0.0
typer>=0.12.0
rich>=13.7.0
pyyaml>=6.0.0
pytest>=8.0.0
pytest-cov>=4.0.0
```

---

## 3. Architecture Trade-Off Analysis

### 3.1 Static AST Inspection vs. Runtime Dynamic Introspection
- **Runtime Introspection (`importlib`, `inspect.signature`)**:
  - *Cons*: Requires executing arbitrary code from inspected repositories, creating major security vulnerabilities (arbitrary code execution), dependency conflicts, and crashes if requirements are uninstalled.
  - *Decision*: **REJECTED**.
- **Static AST Inspection (`ast.parse`)**:
  - *Pros*: Completely safe, zero code execution, works on incomplete or uninstalled packages, sub-millisecond parsing speed.
  - *Decision*: **ADOPTED**.

### 3.2 Surgical Diffs vs. Whole-Document Rewriting
- **Whole-Document LLM Rewriting**:
  - *Cons*: Expensive token usage, risks hallucinating or discarding unrelated prose, destroys custom markdown formatting, impossible to review cleanly in PRs.
  - *Decision*: **REJECTED**.
- **Surgical AST-Grounded Unified Diffs**:
  - *Pros*: Modifies strictly the lines containing obsolete parameters, signatures, or examples; 100% human-reviewable diffs.
  - *Decision*: **ADOPTED**.
