# Changelog

All notable changes to Yap will be documented in this file.
Yap is the new name of the project previously published as **Agent Stack**.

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
