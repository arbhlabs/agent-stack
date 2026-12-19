# Compatibility

| Client | Detection | Files Managed | Notes |
|---|---|---|---|
| **Claude Code** | `~/.claude` or `claude` on `PATH` | `~/.claude/CLAUDE.md` (marked block), `~/.claude/skills/`, optional `agentStackHooks` in `~/.claude/settings.json` | Unrelated keys in `settings.json` are preserved. |
| **Codex** | `~/.codex` or `codex` on `PATH` | `~/.codex/AGENTS.md` (marked block), `~/.agents/skills/` | Unrelated sections remain untouched. |
| **GitHub Copilot** | `~/.copilot` or `gh` on `PATH` | `~/.copilot/plugins/agent-stack/plugin.json` and `hooks/copilot_hook.py` | Installed third-party plugins are preserved. |
| **Antigravity** | `~/.gemini` or `agy` on `PATH` | `~/.gemini/GEMINI.md` (marked block), `~/.gemini/config/skills.json`, `~/.gemini/config/hooks.json` | Declares `gemini-helium-*` as default and `gemini-4-hydrogen-*` as same-effort fallback; never switches model families silently. |

## Operating Systems
- **Windows (primary):** PowerShell 5.1+ / pwsh + Python 3.10+.
- **macOS / Linux:** Bash + Python 3.10+ via `./install.sh`.

## Obsidian Support
- `--brain obsidian` creates `~/AgentStackVault/` with `.obsidian/` and wiki-link Markdown files.
- `--brain markdown` creates `~/AgentStackBrain/` with identical plain Markdown files.
- `--brain none` skips Brain creation completely.
