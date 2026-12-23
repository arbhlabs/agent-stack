# Freebuff Desktop and CLI

Agent Stack supports Freebuff Desktop and the Freebuff CLI (`npm install -g freebuff`, verified against CLI `0.2.26`). Freebuff is not affiliated with Agent Stack.

## What Agent Stack installs for Freebuff

| Item | Path | Notes |
|---|---|---|
| Global rules block | `~/.AGENTS.md` | Marked with `<!-- AGENT-STACK:START -->` / `<!-- AGENT-STACK:END -->`. Existing text is preserved. |
| Lazy skills | `~/.agents/skills/<name>/SKILL.md` | The same shared folder Codex uses. Installed once, skipped on repeat runs. |
| Portable Brain | `~/AgentStackBrain/` or `~/AgentStackVault/` | Optional. Works without Obsidian (`--brain markdown`). |

Agent Stack does **not** modify `~/.config/manicode/`, `~/.config/freebuff-desktop/state.json`, or any project `.freebuff/` folder. Those hold login state, chat history, and project data. Credentials and transcripts stay out of the repository and out of the Brain.

## Setup

```powershell
# Preview for Freebuff only
.\install.ps1 -DryRun -Clients freebuff -Brain markdown

# Install
.\install.ps1 -Clients freebuff -Brain markdown

# Verify
.\scripts\doctor.ps1
```

```bash
# macOS / Linux
./install.sh --dry-run --clients freebuff --brain markdown
./install.sh --clients freebuff --brain markdown
python3 scripts/doctor.py
```

`--clients auto` detects Freebuff when `freebuff` is on `PATH` or when `~/.freebuff`, `~/.config/freebuff-desktop`, or `~/.config/manicode` exists.

### Project rules in Freebuff Desktop

Freebuff Desktop reads the project root `AGENTS.md`, but **project instructions are off by default**. Turn them on in Freebuff Desktop settings before you depend on them. The global `~/.AGENTS.md` that the SDK/CLI reads is a separate file.

To give a project the compact Agent Stack rule block, copy the block from [`adapters/freebuff/project-AGENTS.md`](../adapters/freebuff/project-AGENTS.md) into the project's `AGENTS.md`. Keep it short: Freebuff truncates instruction files after 64,000 characters.

### Skill discovery

Freebuff discovers Markdown skills as `<name>/SKILL.md` with YAML frontmatter (`name`, `description`):

- Project: `.agents/skills/` and `.claude/skills/`
- Home (CLI): `~/.agents/skills/` and `~/.claude/skills/`

Agent Stack installs 13 portable skills into `~/.agents/skills/`. Load only the skill whose description matches the task; do not paste all skill bodies into a prompt. Private skills stay external via `--private-skills <path>` and are copied only when you opt in.

## Compaction and model selection

**Codex and Claude Code:** Agent Stack does not change your existing auto-compaction settings. A 180K limit such as Codex `model_auto_compact_token_limit = 180000` or Claude Code `autoCompactWindow` stays exactly as you set it. The installer only adds its own marked rules block, skills, and its own hook key.

**Freebuff:** there is **no documented user configuration key** for a custom auto-compaction token threshold. Checked against Freebuff Desktop `0.0.212` and CLI `0.2.26`: no user setting controls a 180K auto-compact threshold, and Agent Stack does not write an invented key. Freebuff compacts automatically near 80% of the selected model's context window, and `/compact` shortens a chat manually. Instead it gives you portable checkpoints:

```bash
# Save before /compact, handoff, or end of session
python scripts/checkpoint.py save --brain ~/AgentStackBrain \
  --goal "Wire Freebuff adapter" \
  --decision "Reuse ~/.agents/skills" \
  --file "adapters/freebuff/adapter.json" \
  --test "python -m unittest: passed" \
  --next "Update docs" \
  --session my-task --cwd "$PWD"

# Restore once when continuing
python scripts/checkpoint.py restore --brain ~/AgentStackBrain \
  --session my-task --cwd "$PWD"
```

To write checkpoints into an existing Obsidian vault, pass its folder as `--brain` (for example `--brain "~/Path/To/YourVault"`). Notes and state go under `Checkpoints/<client>/` in that vault.

The checkpoint contains the goal, decisions, changed files, test results, and next steps. Secrets are redacted before writing. A restore is returned only once per session and working directory; a second restore returns nothing. The same helper works for handoff to Codex, Claude Code, or Copilot.

**Model selection:** Freebuff models and context windows change often. Pick the model in the Freebuff picker (Desktop selector or CLI `/model`). Prefer a model whose context window fits the task, and check the data-use note on each model row before using private code. Record the chosen model in the checkpoint (`--model`) so the next agent knows which lane was used.

## Health check and lifecycle

`doctor` for Freebuff checks that `~/.AGENTS.md` has the Agent Stack marker and that at least one `SKILL.md` exists under `~/.agents/skills/`. `--dry-run`, idempotent re-install, `--rollback <manifest>`, and `--uninstall` all work the same way as for other clients. Uninstall restores your original `~/.AGENTS.md` and keeps your Brain.

**Limitation:** Freebuff SDK file-change hooks are not supported (the hook runner is a no-op). Agent Stack does not install hooks for Freebuff. Checkpoint save/restore is manual or agent-driven through the rules and the `checkpoint-resume` skill, not automatic.
