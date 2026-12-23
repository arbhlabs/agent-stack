<!-- YAP:START -->
# Yap Global Rules

- **Brain first:** Read `BRAIN_CONTEXT.md` before substantive work. Read deeper notes (`START_HERE.md`, `Daily/`, `Decisions/`, `Playbooks/`) only when the task needs them.
- **Keep it portable:** Never write secrets, tokens, API keys, or personal credentials into memory notes, logs, prompts, or checkpoints.
- **Lazy skills:** Load skills only by matching description when relevant. Do not expand every skill body into context at once.
- **Local checks first:** Use local scripts (`ffprobe`, linters, unit tests, hashing, JSON transforms) before spending a model turn on mechanical checks.
- **One model family per job:** Record the chosen model and effort level; do not switch model families silently inside an active job.
- **Stuck after two tries:** If a task fails or repeats twice, stop and simplify. Summarize what is known, start a smaller step, and suggest a different model or effort level instead of retrying the same prompt.
- **Verify before done:** Run deterministic checks on the real artifact before claiming completion. Report exact commands, outputs, and anything left unverified.
- **Safe edits:** Work reversibly, back up files before modifying user config, and stop before spending money, publishing externally, or deleting unrelated data.
<!-- YAP:END -->
