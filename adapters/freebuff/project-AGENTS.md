<!-- YAP:FREEBUFF-PROJECT:START -->
# Yap project rules (Freebuff)

- **Brain first:** Read the Yap Brain `BRAIN_CONTEXT.md` before substantive work. Read deeper notes only when the task needs them.
- **Lazy skills:** Freebuff discovers `SKILL.md` files in `.agents/skills/` and `~/.agents/skills/`. Load a skill only when its description matches the task.
- **Checkpoint before handoff or compaction:** Save a short checkpoint (goal, decisions, changed files, test results, next steps) with `python <yap>/scripts/checkpoint.py save --brain <brain> ...`.
- **Resume once:** On a continuation, run `python <yap>/scripts/checkpoint.py restore --brain <brain>` and read it once before editing.
- **Verify before done:** Run deterministic checks and report exact commands, outputs, and unverified parts.
<!-- YAP:FREEBUFF-PROJECT:END -->
