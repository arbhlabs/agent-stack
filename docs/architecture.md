# Architecture

Yap has two layers: a friendly Windows entry point, and a client-neutral stack installer.

```text
yap/
  bootstrap.ps1            One-line Windows bootstrapper: UAC, download, Python check, PATH shim, menu
  yap.ps1                  Local launcher for the `yap` command
  scripts/
    yap_tui.py             Terminal GUI (dark slate + orange, stdlib only)
    yap.py                 `yap` command: menu, talk, doctor, install, plan
    yap_setup.py           Agent app detection, install planning, streaming commands
    install_core.py        Transactional installer, rollback, uninstall, legacy cleanup
    checkpoint.py          Portable checkpoint save/restore-once CLI (no hooks needed)
    doctor.py              Profile health check (human + JSON)
    sanitize_report.py     Strict privacy/credential scanner
  core/
    checkpoint_engine.py   Locking, atomic writes, secret redaction, restore-once
    rules/GLOBAL_RULES.md  Compact cross-client rule block
    skills/                13 portable lazy-loaded skills
    brain/                 Plain Markdown + Obsidian-ready templates, including Playbooks/when-stuck.md
    templates/             Bounded job brief & result templates
  adapters/
    claude/                Claude Code metadata
    codex/                 Codex metadata
    freebuff/              Freebuff metadata + project AGENTS.md template
    copilot/               Copilot plugin manifest + hook bridge
    antigravity/           Antigravity model policy + hook bridge
  tests/                   Unit tests
  demo/                    Historical v0.1.0 launch reel assets
```

## Install flow

1. `bootstrap.ps1` elevates once, downloads the repository archive into `%LOCALAPPDATA%\Yap\app`, ensures Python 3.10+, registers `yap.cmd` in `%LOCALAPPDATA%\Yap\bin`, and adds that folder to the user PATH.
2. `yap_tui.py` shows two screens: agent selection and options (Brain mode, voice tips).
3. The install worker runs `yap_setup.install_agent_app()` for each selected agent (winget for Node.js when missing, then `npm install -g`), then calls `install_core.run_install()` for rules, skills, Brain and hooks.
4. The ready screen starts the chosen agent in the same console and reminds the user to press **Win+H**.

## Design principles

1. **No destructive edits:** Markdown rules are merged inside `<!-- YAP:START -->` / `<!-- YAP:END -->` markers. Old `AGENT-STACK` blocks from the previous name are removed during install. JSON configs are parsed and merged structurally; malformed JSON aborts safely and names the file.
2. **Atomic & locked state:** Shared checkpoint and manifest files use lockfiles and temp-file replacement.
3. **SHA-256 rollback manifests:** Every modified file is backed up under `~/.yap/backups/<timestamp>/` before writing. Manifest names use microsecond timestamps so fast repeated installs never overwrite each other.
4. **True original on uninstall:** Uninstall reads manifests oldest-first, so the first backup for each file (or "did not exist") is restored even after an edit and re-install. Legacy `~/.agent-stack` manifests are read too.
5. **Partial failures are recorded:** If one client fails, the changes already written are still recorded in a manifest so rollback and uninstall can clean them up.
6. **Brain is never deleted:** Neither rollback, uninstall, nor bootstrap removes the Brain folder.
7. **Restore-once checkpoints:** A saved checkpoint is injected into the next matching `SessionStart` once (`generation > restored_generation`) and never bleeds into a different session.
8. **Private skills stay external:** `--private-skills` lets users wire their own local folder without shipping personal workflows in the public repo.
