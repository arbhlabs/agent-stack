# Compatibility

| Client | Detection | Files Managed | Sign-in | Notes |
|---|---|---|---|---|
| **Claude Code** | `~/.claude` or `claude` on `PATH` | `~/.claude/CLAUDE.md` (marked block with Brain path), `~/.claude/skills/`, optional `yapHooks` in `~/.claude/settings.json` | `claude auth login` / `claude auth status` | Unrelated keys in `settings.json` are preserved. Installed by the TUI with `npm install -g @anthropic-ai/claude-code`. |
| **Codex** | `~/.codex` or `codex` on `PATH` | `~/.codex/AGENTS.md` (marked block with Brain path), `~/.agents/skills/` | `codex login` / `codex login status` (also `codex login --device-auth`) | Unrelated sections remain untouched. Installed by the TUI with `npm install -g @openai/codex`. |
| **Freebuff (Desktop + CLI)** | `freebuff` on `PATH`, or `~/.freebuff`, `~/.config/freebuff-desktop`, `~/.config/manicode` | `~/.AGENTS.md` (marked block plus checkpoint/resume addendum), `~/.agents/skills/` (shared with Codex), optional Brain | Inside the app | CLI installed with `npm install -g freebuff`. Freebuff compacts automatically near 80% of model context and `/compact` is manual. SDK hooks are unsupported, so `scripts/checkpoint.py` provides manual save and restore-once. Desktop needs project instructions enabled to read a project `AGENTS.md`; see `adapters/freebuff/project-AGENTS.md`. |
| **GitHub Copilot** | `~/.copilot` or `gh` on `PATH` | `~/.copilot/plugins/yap/plugin.json` and `hooks/copilot_hook.py` | `gh auth login` | Installed third-party plugins are preserved. Needs the `gh` CLI; Yap adds rules and skills only. |
| **Antigravity** | `~/.gemini` or `agy` on `PATH` | `~/.gemini/GEMINI.md` (marked block with Brain path), `~/.gemini/config/skills.json`, `~/.gemini/config/hooks.json` | Inside the app | Metadata in `adapters/antigravity/adapter.json` describes the preferred model family; Yap does not change model settings. Adds rules and skills only. |

## Brain and memory

- Every rules block includes the real Brain folder path (`{{BRAIN_PATH}}` is replaced at install time) and points to `BRAIN_CONTEXT.md` and `Rules/About me.md`.
- The Brain works in Obsidian (`~/YapVault/`) or plain Markdown (`~/YapBrain/`). Obsidian mode installs Obsidian with winget when missing and registers the vault in `%APPDATA%\obsidian\obsidian.json`.
- `yap_onboard.apply_profile()` writes `Rules/About me.md`, fills the template sections of `BRAIN_CONTEXT.md`, and adds `Projects/Start here.md`. It never overwrites a Brain file the user already edited beyond those template markers.

## Password helper

- Detection covers Bitwarden (`Bitwarden.exe`, `bw`), 1Password (`1Password.exe`, `op`), and KeePassXC (`KeePassXC.exe`, `keepassxc-cli`).
- With the helper on, Yap uses the detected manager or installs `Bitwarden.Bitwarden` with winget. It never reads or stores credentials.
- Rules and `Playbooks/Passwords.md` tell agents never to ask for passwords in chat and to keep secrets out of the Brain, logs and checkpoints.

## Old-name compatibility

- Install recognizes `<!-- AGENT-STACK:START -->` / `<!-- AGENT-STACK:END -->` blocks and replaces them with the `YAP` block, so you never get duplicate rules.
- `doctor` accepts either marker and reports the state folder from `~/.yap` or the legacy `~/.agent-stack`.
- `uninstall` and `--rollback` read legacy `~/.agent-stack` manifests, restore true originals, and remove the legacy state folder.
- Env vars: `YAP_BRAIN` is preferred; hooks still fall back to `AGENT_STACK_BRAIN`. The default Brain folder is now `~/YapBrain` (or `~/YapVault`); old `~/AgentStackBrain` and `~/AgentStackVault` folders are left untouched.

## Compaction Compatibility

- **Codex:** existing `model_auto_compact_token_limit` (for example `180000`) is never modified.
- **Claude Code:** existing `autoCompactWindow` (for example `180000`) is never modified.
- **Freebuff:** no documented user threshold key exists; use portable checkpoints and see [freebuff.md](freebuff.md).

## Operating Systems

- **Windows 10 / 11 (primary):** PowerShell 5.1+ and Windows Terminal (recommended for the best color and box drawing). `bootstrap.ps1` works in Windows PowerShell 5.1 and PowerShell 7.
- **macOS / Linux (rules, skills, Brain only):** Bash + Python 3.10+ via `./install.sh`. Agent app installation, sign-in helpers and the setup menu are Windows-only for now.

## Voice input

Windows voice typing (**Win+H**) works in Windows Terminal and in the classic PowerShell console on Windows 10 and 11. Press Win+H inside the agent window, speak, then press Enter to send. Yap does not install any microphone driver or background listener.
