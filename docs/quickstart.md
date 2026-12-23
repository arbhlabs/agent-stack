# Quick Start

## Prerequisites
- Python 3.10 or newer
- At least one supported client (Claude Code, Codex, Freebuff Desktop/CLI, GitHub Copilot, or Antigravity)
- Obsidian is **optional**; plain Markdown mode works everywhere.

## 1. Download & Extract
Download `agent-stack-v0.1.0.zip` from the [GitHub Release](https://github.com/arbhlabs/agent-stack/releases/tag/v0.1.0) and verify its SHA-256 against `agent-stack-v0.1.0.zip.sha256`.

## 2. Dry Run
Preview every planned change before touching your profile:

```powershell
.\install.ps1 -DryRun -Clients auto -Brain markdown
```

To test in a completely isolated directory first:

```powershell
.\install.ps1 -ProfileRoot .\tmp-profile -Clients claude,codex,freebuff,copilot,antigravity -Brain obsidian
python .\scripts\doctor.py --profile-root .\tmp-profile --json
.\install.ps1 -ProfileRoot .\tmp-profile -Uninstall
```

## 3. Install & Verify
```powershell
.\install.ps1 -Clients auto -Brain obsidian
.\scripts\doctor.ps1
```

## Flags Reference
- `--dry-run` / `-DryRun`: preview only.
- `--home` / `--profile-root`: target directory (defaults to user home).
- `--brain obsidian|markdown|none`: Brain vault mode (default `markdown`).
- `--clients auto|claude,codex,freebuff,copilot,antigravity`: client selection.

## Freebuff Desktop / CLI
See [freebuff.md](freebuff.md) for `~/.AGENTS.md` rules, `.agents/skills` discovery, the Desktop project-instructions toggle, model selection, and checkpoint/resume where hooks are unsupported.
- `--private-skills <path>`: optional external user-owned skill directory.
- `--no-hooks`: install rules and skills without lifecycle hooks.
- `--uninstall`: restore originals and remove Agent Stack-owned files (keeps your Brain).
- `--rollback <manifest.json>`: roll back a specific install transaction.
- `--json`: emit machine-readable JSON output.
