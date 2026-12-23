---
name: checkpoint-resume
description: Save a concise portable checkpoint and restore it once when continuing work in a new session or after compaction. Use for handoff between agents or when the context is about to be compacted.
---

# Checkpoint Resume

Checkpoints are plain Markdown plus JSON state under the Brain `Checkpoints/<client>/` folder.
They are client-neutral and work where lifecycle hooks are unavailable (for example Freebuff).

## Save
Run before compaction, handoff, or ending a session:

```bash
python scripts/checkpoint.py save --brain ~/AgentStackBrain \
  --goal "One sentence outcome" \
  --decision "Chosen approach and why" \
  --file "path/changed.py" \
  --test "python -m unittest: 8 passed" \
  --next "Next concrete step" \
  --session my-session --cwd "$PWD"
```

Repeat `--decision`, `--file`, `--test`, and `--next` for each item.
Secrets are redacted before writing.

## Restore once
Run when starting a continuation or a new agent session:

```bash
python scripts/checkpoint.py restore --brain ~/AgentStackBrain \
  --session my-session --cwd "$PWD"
```

The checkpoint is returned only when its generation is newer than the last restored
generation for the same session and working directory. A second restore returns nothing.
Read the current files again before trusting old checkpoint details.
