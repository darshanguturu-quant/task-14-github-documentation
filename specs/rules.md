# Engineering Rules, Guardrails & Quality Standards
## Task 14: GitHub Documentation Agent & Discovery Engine

---

## 1. Non-Negotiable Guardrails

### Guardrail 1: Grounded AST Invariant (Zero-Hallucination)
- **Constraint**: Documentation patches must NEVER document parameters, methods, classes, or CLI flags that do not exist in the codebase AST.
- **Enforcement**:
  - The patch synthesizer cross-references all suggested signatures against the `SymbolTable`.
  - Any proposed parameter not found in `SymbolTable` triggers an immediate validation rejection.

### Guardrail 2: Non-Destructive Surgical Patching
- **Constraint**: The agent must NEVER overwrite or regenerate an entire Markdown document from scratch.
- **Enforcement**:
  - Updates are produced strictly as line-bounded replacement chunks or unified diffs.
  - Surrounding author prose, styling, images, and unrelated sections are preserved byte-for-byte.

### Guardrail 3: Code Example Syntax Validation
- **Constraint**: Every code snippet inside updated documentation MUST be valid, runnable syntax.
- **Enforcement**:
  - The `ASTValidator` parses every python code block using `ast.parse()`.
  - If a code example fails AST parsing (e.g. invalid syntax, unmatched parentheses), the patch is rejected.

### Guardrail 4: Human-in-the-Loop (HITL) Gate
- **Constraint**: Prevent unintended or destructive disk modifications during passive inspection.
- **Enforcement**:
  - Commands `scan` and `diff` operate in read-only preview mode.
  - Command `apply` requires explicit `--apply` flag or interactive `--confirm`. Without confirmation, execution terminates cleanly with a staging diff.

### Guardrail 5: Path Traversal & Write Boundary Protection
- **Constraint**: Documentation updates must never write outside the target repository boundary.
- **Enforcement**:
  - All target file paths are resolved and verified using `path.resolve().relative_to(repo_root)`.
  - Any traversal attempt (e.g. `../../`) raises `PermissionError`.

---

## 2. Quality & Architecture Standards

- **Strict Type Hints**: 100% type-annotated codebase (`typing.List`, `Dict`, `Optional`, `Tuple`, `Path`).
- **Pydantic Validation**: All intermediate models (`DocIssue`, `SymbolSignature`, `PatchChunk`, `SearchResult`) validated via Pydantic v2.
- **Rich Terminal Diagnostics**: Diffs displayed with line numbers and red/green syntax highlighting.
- **Atomic File Writing**: File writes use temporary files replaced atomically to prevent partial writes.
