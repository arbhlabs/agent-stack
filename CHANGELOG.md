# Changelog

All notable changes to Yap will be documented in this file.
Yap is the new name of the project previously published as **Agent Stack**.

## [1.1.2] - 2026-12-25

### Changed
- **Agents read the Brain on the first message.** `GLOBAL_RULES.md` now starts with **First message: read the Brain before you reply.** On the first message of every new chat, before it answers, the agent opens `BRAIN_CONTEXT.md` and `Rules/About me.md` with its file-reading tool. It does this even when the user does not mention the Brain, memory, name or work, and it does not rely on another chat. The installed rule contains the real Brain paths; in Brain mode `none` the Brain lines are left out.
- `BRAIN_CONTEXT.md`, `START_HERE.md`, the Start-here note from onboarding and the Freebuff project rules now say the same thing. The first-chat example asks a normal question instead of telling the user to ask the agent to read the Brain.
- README, quickstart and troubleshooting describe the new first-message rule.

### Added
- **Clean Windows test plan** (`docs/fresh-windows-test-plan.md`): clean VM and fresh-profile options, steps 0–14 with exact commands and pass criteria (baseline, UAC, TUI screens, winget installs, sign-in, Win+H voice, first-message memory, Brain edit, password safety, re-run, uninstall), evidence commands and a result log.
- Regression assertions that the installed rules include the first-message line and Brain paths, and that Brain mode `none` removes them.

## [1.1.1] - 2026-12-23

### Fixed
- **Setup menu crashed after "About you".** Pressing Enter on the last question raised `ValueError: too many values to unpack` in `_run_install` because install step messages have three parts. The menu now reads the step label and status correctly, and the install screen can no longer spin forever if the worker stops without a result.
- **`--dry-run` and `--home` were ignored when running the menu script directly**, so a preview could perform a real install into the real profile. `yap_tui.py` now reads the command-line arguments; `yap menu --dry-run --home <dir>` and direct runs stay isolated.
- **`yap uninstall` printed nothing about what it changed.** It now lists restored original files, removed Yap entries, and the Brain files it kept.

### Added
- Regression tests for the install queue handling, a stopped worker, and command-line argument parsing (36 tests total).

## [1.1.0] - 2026-12-23

### Added
- **"About you" onboarding step** in the setup menu (name, work, what to help with). Yap writes `Rules/About me.md`, fills the template sections of `BRAIN_CONTEXT.md`, and creates `Projects/Start here.md`, so every agent knows the user from the first chat.
- **Brain path in every agent's rules.** The installer replaces the `{{BRAIN_PATH}}` placeholder in `GLOBAL_RULES.md` with the real Brain folder and points at `BRAIN_CONTEXT.md` and `Rules/About me.md`.
- **Obsidian auto setup.** Choosing the Obsidian vault installs Obsidian with winget when missing, creates `YapVault`, registers it in `%APPDATA%\obsidian\obsidian.json` (one-time backup kept), and adds **Open my Brain in Obsidian** to the ready screen.
- **Guided sign-in.** The worker checks `codex login status` and `claude auth status`. The ready screen shows signed-in state and offers **Sign in and start Codex now** / **Sign in and start Claude Code now**, which run `codex login` or `claude auth login` in the browser, then start the agent. New `yap signin [client]` command.
- **Optional password helper.** Detects Bitwarden, 1Password or KeePassXC; otherwise installs free Bitwarden with winget. Adds safe password rules and `Playbooks/Passwords.md`; Yap never stores passwords in the Brain.
- New tests for memory/rules injection, onboarding notes, Obsidian registration, password detection, sign-in status commands, the full onboarding worker, and `yap signin`.

### Changed
- The setup menu now has three steps: agents, options (Brain / Passwords / Voice tips), and about you.
- README and docs updated for memory, sign-in, Obsidian, and password help.

## [1.0.0] - 2026-12-23

### Added
- **Rebrand to Yap**: new name, hero artwork, plain-language README, and `yap` command. Markers, state folder (`~/.yap`), Brain folders (`~/YapBrain`, `~/YapVault`), hooks (`yapHooks`) and env vars (`YAP_BRAIN`) use the new name, with automatic cleanup of old `AGENT-STACK` blocks and manifests.
- **One-line Windows bootstrap** (`bootstrap.ps1`): `irm https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.ps1 | iex`. Elevates once with UAC, downloads Yap to `%LOCALAPPDATA%\Yap\app`, installs Python 3.10+ with winget when missing, registers `yap` on the user PATH, and opens the menu.
- **Terminal setup menu** (`scripts/yap_tui.py`): dark slate and orange full-screen UI with keyboard navigation. Pick agents (Codex, Claude Code, Freebuff, GitHub Copilot, Antigravity), choose Brain mode and voice tips, watch live install progress, then start the agent or open the Brain folder.
- **Agent app installation** (`scripts/yap_setup.py`): detects installed apps, installs Node.js LTS with winget when needed, and runs `npm install -g` for `@openai/codex`, `@anthropic-ai/claude-code` and `freebuff`.
- **`yap` command** (`scripts/yap.py`, `yap.ps1`): `yap` menu, `yap talk [agent]`, `yap doctor`, `yap plan --json`, `yap uninstall`, `yap version`.
- **Voice start**: the ready screen and `yap talk` show the Windows **Win+H** voice typing steps ("Press Win+H, talk, press Enter to send").
- **New rule and playbook**: "Stuck after two tries" rule in `GLOBAL_RULES.md` and `Playbooks/when-stuck.md`, plus a plain-language "When the agent is stuck" README section.
- Tests for install regressions, legacy migration, the TUI frames and key handling, the dry-run install worker, setup planning and the `yap` CLI.

### Fixed
- Rollback no longer deletes Brain files (`owner="brain"` is skipped).
- A partial multi-client install now still writes a manifest, so rollback and uninstall can clean it up.
- Uninstall after editing a file and re-installing now restores the true original from the oldest backup, not the intermediate backup.
- `--clients auto` now fails with a clear message when no agent is detected instead of silently installing nothing.
- Manifest and backup names include microseconds so quick repeat installs do not overwrite earlier manifests.
- `install.ps1` no longer forces `--brain markdown` when `-Brain` is not given.

## [Unreleased]

### Added
- Freebuff Desktop and CLI adapter: global marked rules block in `~/.AGENTS.md`, lazy Markdown skills in shared `~/.agents/skills/`, detection, `doctor` check, uninstall/rollback support, and project `AGENTS.md` template.
- Portable checkpoint save and restore-once CLI (`scripts/checkpoint.py`) and `checkpoint-resume` skill for clients without hooks, including Freebuff.
- Freebuff guide (`docs/freebuff.md`) covering setup, skill discovery, model selection, privacy, handoff, and the compaction limitation.

## [0.1.0] - 2026-12-20

### Added
- Client-neutral `core/` containing compact global rules, 12 portable skills, job templates, and a Markdown Brain vault template (`obsidian`, `markdown`, or `none`).
- Client adapters for Claude Code, Codex, GitHub Copilot, and Antigravity.
- Safe one-command installer (`install.ps1` and `install.sh`) backed by `scripts/install_core.py`:
  - `--dry-run`, `--profile-root`, `--brain`, `--clients`, `--private-skills`, `--no-hooks`, `--uninstall`, and `--rollback`.
  - Structured JSON/TOML/Markdown merging that preserves unrelated user settings.
  - File locking, atomic writes, timestamped backups, and SHA-256 rollback manifests.
  - Idempotent re-installs and ownership-scoped uninstalls.
- Machine-readable and human-readable `doctor` health check (`scripts/doctor.py` and `scripts/doctor.ps1`).
- Privacy and leak sanitizer (`scripts/sanitize_report.py`).
- Automated test suite covering dry-run, idempotent install, uninstall ownership, restore-once checkpoints, and client adapters.
- Original 1080x1920 Remotion launch reel, poster frame, SRT captions, audio/video QA gates, and Instagram staging kit in `demo/`.
- GitHub Actions CI workflow running unit tests and strict sanitization.
