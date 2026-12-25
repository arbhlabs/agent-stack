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

- **Step 1 — Pick your AI agent:** tick Codex, Claude Code, Freebuff, Copilot or Antigravity. Codex and Claude Code are ticked by default. Press **Enter**.
- **Step 2 — Make it yours:**
  - **Brain:** Obsidian vault (`YapVault`) is selected by default; Yap installs Obsidian when missing and registers the vault. You can switch to a simple folder (`YapBrain`) or none with the arrow keys.
  - **Passwords:** On installs free Bitwarden if you have no password manager, or uses your existing one (Bitwarden, 1Password, KeePassXC). Yap never saves passwords in the Brain.
  - **Voice tips:** shows the Win+H steps at the end.
- **Step 3 — About you:** your name, what you do, and what you want help with. Yap writes this to `Rules/About me.md` and `BRAIN_CONTEXT.md` so every agent knows you. Any field can be left empty.
- **Installing:** Yap installs the chosen agent apps (`npm install -g @openai/codex`, `npm install -g @anthropic-ai/claude-code`, `npm install -g freebuff`), Node.js (winget) and Obsidian (winget) when needed, then rules, 13 skills, Brain files and checkpoints.
- **Ready:** the screen shows which agents are signed in. Pick **Sign in and start Codex now** or **Sign in and start Claude Code now**. A browser opens for sign-in (Google, Microsoft or email). After sign-in the agent starts in the same window. Press **Win+H**, talk, and press **Enter** to send.

## How memory works

- Each agent's rules block includes the absolute path to your Brain folder and tells the agent to read `BRAIN_CONTEXT.md` and `Rules/About me.md` on the first message of every new chat, before it replies, even when you do not mention the Brain.
- `BRAIN_CONTEXT.md` holds a short "About me" summary and your active focus.
- `Rules/About me.md` is the editable profile page (name, work, help topics, agents, password manager).
- `Playbooks/Passwords.md` and `Playbooks/when-stuck.md` give agents safe, repeatable steps.

## Sign-in commands

| Agent | Sign in | Check status |
|---|---|---|
| Codex | `codex login` (or `yap signin codex`) | `codex login status` |
| Claude Code | `claude auth login` (or `yap signin claude`) | `claude auth status` |

If the browser does not open for Codex, run `codex login --device-auth` to use a link and one-time code.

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

To check a clean Windows PC or VM against exact pass criteria, follow [fresh-windows-test-plan.md](fresh-windows-test-plan.md).

## The `yap` command

| Command | What it does |
|---|---|
| `yap` | Opens the terminal setup menu |
| `yap talk [codex\|claude\|freebuff]` | Signs in if needed, then starts an installed agent |
| `yap signin [codex\|claude]` | Runs the browser sign-in for an agent |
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
