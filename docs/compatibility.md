# Compatibility

| Client | Detection | Files Managed | Notes |
|---|---|---|---|
| **Claude Code** | `~/.claude` or `claude` on `PATH` | `~/.claude/CLAUDE.md` (marked block), `~/.claude/skills/`, optional `agentStackHooks` in `~/.claude/settings.json` | Unrelated keys in `settings.json` are preserved. |
| **Codex** | `~/.codex` or `codex` on `PATH` | `~/.codex/AGENTS.md` (marked block), `~/.agents/skills/` | Unrelated sections remain untouched. |
| **Freebuff (Desktop + CLI)** | `freebuff` on `PATH`, or `~/.freebuff`, `~/.config/freebuff-desktop`, `~/.config/manicode` | `~/.AGENTS.md` (marked block plus checkpoint/resume addendum), `~/.agents/skills/` (shared with Codex), optional Brain | No invented compaction key. Freebuff compacts automatically near 80% of model context and `/compact` is manual. SDK hooks are unsupported, so `scripts/checkpoint.py` provides manual save and restore-once. Desktop needs project instructions enabled to read a project `AGENTS.md`; see `adapters/freebuff/project-AGENTS.md`. |
| **GitHub Copilot** | `~/.copilot` or `gh` on `PATH` | `~/.copilot/plugins/agent-stack/plugin.json` and `hooks/copilot_hook.py` | Installed third-party plugins are preserved. |
| **Antigravity** | `~/.gemini` or `agy` on `PATH` | `~/.gemini/GEMINI.md` (marked block), `~/.gemini/config/skills.json`, `~/.gemini/config/hooks.json` | Declares `gemini-helium-*` as default and `gemini-4-hydrogen-*` as same-effort fallback; never switches model families silently. |

## Compaction Compatibility
- **Codex:** existing `model_auto_compact_token_limit` (for example `180000`) is never modified.
- **Claude Code:** existing `autoCompactWindow` (for example `180000`) is never modified.
- **Freebuff:** no documented user threshold key exists; use portable checkpoints and doc the limitation. See [freebuff.md](freebuff.md).

## Operating Systems
- **Windows (primary):** PowerShell 5.1+ / pwsh + Python 3.10+.
- **macOS / Linux:** Bash + Python 3.10+ via `./install.sh`.

## Obsidian Support
- `--brain obsidian` creates `~/AgentStackVault/` with `.obsidian/` and wiki-link Markdown files.
- `--brain markdown` creates `~/AgentStackBrain/` with identical plain Markdown files.
- `--brain none` skips Brain creation completely.
