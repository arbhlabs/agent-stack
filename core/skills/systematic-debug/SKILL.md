---
name: systematic-debug
description: Diagnose bugs, crashes, and failing checks by isolating root causes before editing. Use when tests fail or behavior regresses.
---

# Systematic Debug

1. Reproduce the failure with the smallest deterministic command.
2. Read the exact error message and surrounding lines before hypothesizing.
3. Isolate one variable at a time; check environment, paths, inputs, and versions.
4. Fix the root cause cleanly—do not suppress warnings or bypass assertions.
5. Re-run the original failing check plus a regression test covering the defect.
