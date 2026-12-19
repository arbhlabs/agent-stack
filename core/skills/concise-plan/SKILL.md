---
name: concise-plan
description: Write short, ordered implementation plans with clear checkpoints. Use before multi-file changes or tasks spanning multiple tool calls.
---

# Concise Plan

1. Group related edits into 3-7 concrete steps.
2. Identify the files to create or change in each step.
3. Name the verification command for each milestone.
4. Flag any irreversible step (migrations, releases, deletions) before executing it.
5. Update step status as work progresses; do not leave stale plans behind.

Favor direct execution over lengthy prose. If a change is trivial (1-2 edits), skip the written plan.
