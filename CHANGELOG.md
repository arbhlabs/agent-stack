# Changelog

All notable changes to Agent Stack will be documented in this file.

## [Unreleased]

### Added
- Freebuff Desktop and CLI adapter: global marked rules block in `~/.AGENTS.md`, lazy Markdown skills in shared `~/.agents/skills/`, detection, `doctor` check, uninstall/rollback support, and project `AGENTS.md` template.
- Portable checkpoint save and restore-once CLI (`scripts/checkpoint.py`) and `checkpoint-resume` skill for clients without hooks, including Freebuff.
- Freebuff guide (`docs/freebuff.md`) covering setup, skill discovery, model selection, privacy, handoff, and the compaction limitation.
- Tests for Freebuff fresh install, existing install, repeat install, dry-run, rollback, uninstall, skill discovery, shared Codex skills, and checkpoint restore-once.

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
