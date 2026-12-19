---
name: code-review-guard
description: Review diffs for correctness, security, regression risk, and maintainability. Use before committing, releasing, or merging changes.
---

# Code Review Guard

Check changes against five lenses:

1. **Correctness:** Edge cases, empty inputs, malformed configs, error paths, off-by-one bugs.
2. **Safety & Security:** Path traversal, command injection, unsafe overwrites, secret leakage.
3. **Preservation:** Unrelated user settings and existing tests remain untouched.
4. **Simplicity:** Reuse shared helpers; remove dead code and redundant branching.
5. **Proof:** Every bug fix carries an automated check that fails if the defect returns.
