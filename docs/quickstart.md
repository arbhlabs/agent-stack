# Quick Start

## One-line install (Windows 10 / 11)

```powershell
irm https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.ps1 | iex
```

The bootstrapper asks for Administrator rights once (click **Yes** in the Windows prompt), then:

1. Downloads Yap to `%LOCALAPPDATA%\Yap\app`.
2. Installs Python 3.10+ with winget if it is missing.
3. Adds the `yap` command to your user PATH.
4. Opens the terminal setup menu.

In the menu:

- **Step 1:** tick the agents you want. Codex and Claude Code are ticked by default. Press **Enter**.
- **Step 2:** choose the Brain folder and voice tips. Press **Enter** to install.
- **Ready:** choose **Start Codex now** or **Start Claude Code now**. Sign in when the agent asks.
- In the agent window, press **Win+H** to talk, then **Enter** to send.

The menu installs the agent app itself (`npm install -g @openai/codex`, `npm install -g @anthropic-ai/claude-code`, `npm install -g freebuff`) and installs Node.js with winget when needed.

## Manual install (any OS)

Requirements: Python 3.10+ and at least one supported client. Obsidian is optional.

```powershell
# Windows: preview, then install
.\install.ps1 -DryRun -Clients codex,claude -Brain markdown
.\install.ps1 -Clients codex,claude -Brain obsidian
.\scripts\doctor.ps1
```

```bash
# macOS / Linux: rules, skills and Brain only
./install.sh --dry-run --clients codex,claude --brain markdown
./install.sh --clients codex,claude --brain markdown
python3 scripts/doctor.py
```

To test in an isolated folder first:

```powershell
.\install.ps1 -ProfileRoot .\tmp-profile -Clients codex,claude,freebuff,copilot,antigravity -Brain obsidian
python .\scripts\doctor.py --profile-root .\tmp-profile --json
.\install.ps1 -ProfileRoot .\tmp-profile -Uninstall
```

## The `yap` command

| Command | What it does |
|---|---|
| `yap` | Opens the terminal setup menu |
| `yap talk [codex\|claude\|freebuff]` | Starts an installed agent so you can talk to it |
| `yap doctor` | Checks rules, skills, hooks and Brain |
| `yap plan --json` | Prints the install plan without changing files |
| `yap uninstall` | Restores originals, removes Yap entries, keeps your Brain |
| `yap version` | Prints the version |

After installing, open a **new** PowerShell window so the new `yap` command is on PATH. You can also run `.\yap.ps1` from a clone.

## Installer flags

- `--dry-run` / `-DryRun`: preview only.
- `--home` / `--profile-root`: target folder (defaults to your home folder).
- `--brain obsidian|markdown|none`: Brain mode (default `markdown`). Obsidian creates `~/YapVault/`; Markdown creates `~/YapBrain/`.
- `--clients auto|codex,claude,freebuff,copilot,antigravity`: client selection. `auto` fails with a clear message when nothing is detected.
- `--private-skills <path>`: optional external folder of your own skills.
- `--no-hooks`: rules and skills only.
- `--uninstall`: restore originals and remove Yap-owned files (keeps your Brain).
- `--rollback <manifest.json>`: roll back one install transaction (keeps your Brain).
- `--json`: machine-readable output.

## Freebuff Desktop / CLI

See [freebuff.md](freebuff.md) for `~/.AGENTS.md` rules, `.agents/skills` discovery, the Desktop project-instructions toggle, model selection, and checkpoint/resume where hooks are unsupported.
