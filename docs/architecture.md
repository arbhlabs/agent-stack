# Architecture

Yap has two layers: a friendly Windows entry point, and a client-neutral stack installer.

```text
yap/
  bootstrap.ps1            One-line Windows bootstrapper: UAC, download, Python check, PATH shim, menu
  yap.ps1                  Local launcher for the `yap` command
  scripts/
    yap_tui.py             Terminal GUI (dark slate + orange, stdlib only)
    yap.py                 `yap` command: menu, talk, signin, doctor, install, plan
    yap_setup.py           Agent app installs, sign-in checks, Obsidian/Bitwarden detection, streaming commands
    yap_onboard.py         Profile notes, BRAIN_CONTEXT update, Obsidian vault registration
    install_core.py        Transactional installer, rollback, uninstall, legacy cleanup
    checkpoint.py          Portable checkpoint save/restore-once CLI (no hooks needed)
    doctor.py              Profile health check (human + JSON)
    sanitize_report.py     Strict privacy/credential scanner
  core/
    checkpoint_engine.py   Locking, atomic writes, secret redaction, restore-once
    rules/GLOBAL_RULES.md  Compact cross-client rule block with the {{BRAIN_PATH}} placeholder
    skills/                13 portable lazy-loaded skills
    brain/                 Markdown + Obsidian templates: BRAIN_CONTEXT, START_HERE,
                           Rules/About me.md, Playbooks/when-stuck.md, Playbooks/Passwords.md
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

## First-run flow

1. `bootstrap.ps1` elevates once, downloads the repository archive into `%LOCALAPPDATA%\Yap\app`, ensures Python 3.10+, registers `yap.cmd` in `%LOCALAPPDATA%\Yap\bin`, and adds that folder to the user PATH.
2. `yap_tui.py` shows three screens:
   - **Agents:** pick Codex, Claude Code, Freebuff, Copilot, Antigravity (Codex + Claude default on a fresh PC).
   - **Options:** Brain mode (Obsidian installs and registers `YapVault`), password helper (uses an existing manager or installs Bitwarden; never stores passwords), voice tips.
   - **About you:** name, work, what you want help with (optional text fields).
3. The install worker runs `yap_setup.install_agent_app()` for each selected terminal agent (winget for Node.js when missing, then `npm install -g`), optional Bitwarden and Obsidian steps, then `install_core.run_install()` for rules, skills, Brain and hooks.
4. `yap_onboard.apply_profile()` writes `Rules/About me.md`, updates the template sections of `BRAIN_CONTEXT.md`, and creates `Projects/Start here.md`. For Obsidian mode, `register_obsidian_vault()` adds the vault to `%APPDATA%\obsidian\obsidian.json` (with a one-time backup) so the vault opens straight away.
5. The worker checks sign-in with `codex login status` / `claude auth status`. The ready screen shows the state and starts sign-in (`codex login`, `claude auth login`) plus the agent in the same console.
6. The ready screen also offers **Open my Brain in Obsidian** (when available) and **Open my Brain folder**.

## Design principles

1. **No destructive edits:** Markdown rules are merged inside `<!-- YAP:START -->` / `<!-- YAP:END -->` markers. Old `AGENT-STACK` blocks from the previous name are removed during install. JSON configs are parsed and merged structurally; malformed JSON aborts safely and names the file.
2. **Every agent knows the Brain:** the installer replaces the `{{BRAIN_PATH}}` line in the rules block with the real Brain folder path. Without a Brain, the line is removed.
3. **Atomic & locked state:** Shared checkpoint and manifest files use lockfiles and temp-file replacement.
4. **SHA-256 rollback manifests:** Every modified file is backed up under `~/.yap/backups/<timestamp>/` before writing. Manifest names use microsecond timestamps so fast repeated installs never overwrite each other.
5. **True original on uninstall:** Uninstall reads manifests oldest-first, so the first backup for each file (or "did not exist") is restored even after an edit and re-install. Legacy `~/.agent-stack` manifests are read too.
6. **Partial failures are recorded:** If one client fails, the changes already written are still recorded in a manifest so rollback and uninstall can clean them up.
7. **Brain is never deleted:** Neither rollback, uninstall, nor bootstrap removes the Brain folder.
8. **Secrets stay out:** Rules forbid passwords in the Brain or chat. The password helper only installs/uses a password manager and writes safe steps to `Playbooks/Passwords.md`.
9. **Restore-once checkpoints:** A saved checkpoint is injected into the next matching `SessionStart` once (`generation > restored_generation`) and never bleeds into a different session.
10. **Private skills stay external:** `--private-skills` lets users wire their own local folder without shipping personal workflows in the public repo.
