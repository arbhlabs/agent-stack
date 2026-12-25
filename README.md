# Yap

**One command. Then just yap.**

![Yap setup menu in a Windows terminal](docs/assets/yap-hero.svg)

[![CI](https://github.com/arbhlabs/yap/actions/workflows/ci.yml/badge.svg)](https://github.com/arbhlabs/yap/actions/workflows/ci.yml)
[![Latest release](https://img.shields.io/github/v/release/arbhlabs/yap?color=f97316)](https://github.com/arbhlabs/yap/releases/latest)
[![License: MIT](https://img.shields.io/badge/license-MIT-f59e0b)](LICENSE)
[![Windows 10 / 11](https://img.shields.io/badge/Windows-10%20%7C%2011-1e293b)](#quick-start-windows)

Yap sets up an AI agent on your Windows PC — **Codex**, **Claude Code**, or both — in one command.
It asks your name and your work once, so the agent **remembers you**. It sets up your Brain folder (Obsidian if you use it), helps you sign in, and then you press **Win+H** and talk.
No coding, no config files, no setup skills needed.

> **New in v1.1.2:** every agent opens your Brain on the first message of a new chat, before it replies. You do not need to tell it to read your Brain. See the [changelog](CHANGELOG.md).

---

## Quick start (Windows)

1. Click **Start**, type **PowerShell**, and open it. A normal window is fine.
2. Copy this line, paste it into PowerShell, and press **Enter**:

```powershell
irm https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.ps1 | iex
```

3. Windows asks **"Do you want to allow this app to make changes?"** Click **Yes**.
   Yap needs Administrator rights once to install tools. It makes no other system changes.
4. A dark menu opens. Keep **Codex** and **Claude Code** ticked (or pick just one) and press **Enter**.
5. On the next screen, keep **Brain: Obsidian vault** (Yap installs Obsidian if you do not have it), password help and voice tips, then press **Enter**.
6. Tell Yap about you: your name, what you do, and what you want help with. Press **Enter** through the fields. (You can leave any field empty.)
7. Yap installs everything. Wait a few minutes the first time.
8. On the last screen, pick **Sign in and start Codex now** or **Sign in and start Claude Code now** and press **Enter**.
9. A **browser window opens for sign-in**. Use Google, Microsoft, or email. Finish there, then come back to the PowerShell window.
10. Inside the agent, press **Win+H**, say what you want, and press **Enter** to send.

That's it. From then on, type `yap` in any PowerShell window to open the menu again.

> **No microphone?** You can type your message and press Enter. Voice is a shortcut, not a requirement.

## Your agent knows you

On first run Yap asks three short questions and saves the answers on your PC in the Brain folder:

- `Rules/About me.md` — your name, work, what you want help with, your agents, your password manager.
- `BRAIN_CONTEXT.md` — a short summary your agent reads on the first message of every chat.
- `Projects/Start here.md` — first things to try.

Every agent gets one strong rule: on the first message of every new chat, before it replies, it opens `BRAIN_CONTEXT.md` and `Rules/About me.md` in your Brain folder. You do not need to tell it to read your Brain. So a new chat can start with a normal question:

> "Help me plan my next task and ask for the details you need."

**To change what the agent knows:** open `YapBrain` (or `YapVault` in Obsidian) and edit `Rules/About me.md`. Changes apply to the next chat.

## Signing in

You need a **ChatGPT account** for Codex or a **Claude account** for Claude Code (Claude Pro, Max, Team or Console). Both open a browser window and both accept **Google sign-in** on their sign-in pages.

- **Browser does not open:** copy the link from PowerShell into your browser.
- **The browser shows a code instead of returning:** paste the code into PowerShell.
- **Try again later:** type `yap signin codex` or `yap signin claude`.
- **Still stuck:** `codex login --device-auth` signs in with a link and a one-time code on your phone.

## What to say first

Talk to your agent the way you would brief a new engineer. Give it the details you have.

| You want to… | Try saying… |
|---|---|
| Check a design | "Help me plan a tolerance stack-up for this bracket. Here are the dimensions: …" |
| Write a risk file | "Draft a risk analysis table for a catheter hub using ISO 14971 categories. Ask me for anything missing." |
| Research a topic | "Research FDA guidance on sterilization of reusable devices. Summarize the key points and link the sources." |
| Fix a macro | "Write a SolidWorks macro that exports every open drawing to PDF in one folder." |
| Understand an error | "Explain this error message and tell me how to fix it: …" |
| Think it through | "Ask me five questions about this problem before you suggest a solution." |

**Tip:** Paste drawing notes, dimensions, or error text. The agent cannot see your screen unless you show it or describe it.

## Which agent should I pick?

| Agent | Best for | Cost feel |
|---|---|---|
| **Codex** (OpenAI) | Quick edits, macros, everyday questions, fast drafts | Fast and budget friendly |
| **Claude Code** (Anthropic) | Careful engineering analysis, long documents, risk files, research | Stronger on hard problems |

Yap ticks **both** by default. Try each one on a real task and use the one you like. You can change the selection any time with `yap`.

## What Yap sets up

- **The agent app itself** — installs Codex and/or Claude Code (and Freebuff if selected), including Node.js when needed.
- **A shared rulebook** — every agent gets the same short rules: read your Brain before its first reply, stay concise, check its own work, never store secrets, and stop instead of retrying a failing approach forever.
- **13 reusable skills** — planning, debugging, code review, design, verification, checkpoints and more. Agents load only the skill a task needs.
- **A Brain folder** — a plain folder of notes (`YapBrain`, or `YapVault` if you use Obsidian). Yap fills in `Rules/About me.md` during setup. Your agent reads the Brain on the first message of every chat, before it replies, so your projects, rules and decisions carry over without being told.
- **Obsidian, ready to open** — if you pick the Obsidian option, Yap installs Obsidian when missing, creates `YapVault`, and adds it to Obsidian's vault list. The ready screen has an **Open my Brain in Obsidian** choice.
- **Password help (optional)** — Yap never saves passwords in the Brain. If you keep the Password helper on, Yap uses your existing password manager (Bitwarden, 1Password or KeePassXC) or installs free **Bitwarden**, and writes safe password steps to `Playbooks/Passwords.md`.
- **Sign-in help** — the ready screen checks whether each agent is signed in and walks you through the browser sign-in (Google, Microsoft or email).
- **Checkpoints** — short save points so a new chat can pick up where the last one stopped.
- **A `yap` command** — type `yap` to reopen the menu, `yap talk` to start your agent, `yap signin` to sign in, `yap doctor` to check health.

Every change is backed up first. Yap never deletes unrelated files, and uninstalling keeps your Brain folder.

## When the agent gets stuck

Long chats, vague questions, or the wrong model can make an agent go in circles. Try these in order:

1. **Start a new chat.** Long chats fill up. One clear sentence in a fresh chat often fixes it.
2. **Ask for a summary first.** Say: *"Summarize what we know in five bullet points. Do not solve anything yet."* Then start a new chat with that summary.
3. **Make the question smaller.** Ask for one step at a time.
4. **Switch the model.** Hard engineering work → strongest model (Claude Code). Simple edits → fast, cheaper model (Codex). If a model fails twice, change model or effort — do not repeat the same prompt.
5. **Show it the data.** Paste the drawing notes, dimensions, or the exact error text.
6. **Save the good parts.** Say: *"Write the decisions we made into my Brain folder."*

Yap also gives the agent a rule for this, and a copy of these steps lives in your Brain folder (`Playbooks/when-stuck.md`).

## Every day

| Task | Do this |
|---|---|
| Open the setup menu | Type `yap` |
| Start your agent and talk | Type `yap talk`, then press **Win+H** |
| Sign in to Codex or Claude Code | Type `yap signin codex` or `yap signin claude` |
| Check that everything works | Type `yap doctor` |
| Change what the agent knows about you | Open `YapBrain` (or `YapVault`) → `Rules/About me.md` |
| Open your Brain folder | Type `yap`, pick **Open my Brain folder** (or **Open my Brain in Obsidian**) |
| Update Yap and your agents | Run the one-line command again; it is safe to repeat |
| Remove Yap (keeps your Brain) | Type `yap uninstall` |

## Privacy and safety

- Yap runs on your computer. It has no server, no account and no telemetry.
- Your prompts, your Brain and your About me answers stay on your PC. Sign-in is handled by Codex or Claude Code directly in your browser.
- Yap never stores passwords. The optional password helper installs or uses a real password manager (Bitwarden, 1Password or KeePassXC) and tells the agent never to ask for a password in chat.
- Never put passwords, API keys or patient data in the Brain folder. Yap redacts common secret patterns in checkpoints, but it cannot catch everything.
- Every file edit is backed up and recorded in a SHA-256 manifest, so `yap uninstall` can restore your original settings.
- Yap is an independent open-source project under the [MIT License](LICENSE). It is **not affiliated with, endorsed by, or sponsored by** Anthropic, OpenAI, Freebuff, GitHub, Google, or Obsidian.

---

## Install with your AI agent (optional)

Already have an agent with terminal access? Paste this prompt into it instead of using the one-liner:

```text
Install Yap from https://github.com/arbhlabs/yap for my current environment. Detect my OS and agent. Clone it to a persistent local folder if it is not already present; preserve existing files and use the repository's installer. Preview with dry-run first, then install with the clients I choose and a Markdown Brain (use Obsidian if I already use it). On Windows use scripts/install_core.py via install.ps1; on macOS/Linux use install.sh. Run the repository's doctor check and report what actually installed. If my agent is unsupported, explain that clearly and use the provided portable rules and skills only if compatible, preserving my existing configuration. Do not change models, expose secrets, or overwrite unrelated settings.
```

## For developers

### Command line

```bash
# Windows, from a clone: the same terminal menu
.\yap.ps1

# Non-interactive install (used by the TUI and by automation)
python scripts/install_core.py --dry-run --clients codex,claude --brain markdown
python scripts/install_core.py --clients codex,claude --brain obsidian
python scripts/yap.py doctor --json
python scripts/yap.py signin codex --dry-run
python scripts/install_core.py --uninstall
python scripts/install_core.py --rollback "$HOME/.yap/manifests/<timestamp>.json"

# macOS / Linux: rules, skills and Brain only (Yap does not install CLI apps there)
./install.sh --clients codex,claude --brain markdown
```

`scripts/install_core.py` accepts `--dry-run`, `--profile-root`, `--brain obsidian|markdown|none`, `--clients auto|codex,claude,freebuff,copilot,antigravity`, `--private-skills <path>`, `--no-hooks`, `--uninstall`, `--rollback <manifest>`, and `--json`.

`scripts/yap_setup.py` plans and installs the agent apps (`@openai/codex`, `@anthropic-ai/claude-code`, `freebuff`) with `npm install -g`, using winget for Node.js when missing. `yap plan --json` prints the plan without touching anything.

### Compatibility

| Client | Rules | Lazy skills | Lifecycle hooks | Status |
|---|---|---|---|---|
| **Codex** | `~/.codex/AGENTS.md` | `~/.agents/skills/` | N/A | Tested on synthetic profiles |
| **Claude Code** | `~/.claude/CLAUDE.md` | `~/.claude/skills/` | Optional `yapHooks` entry in `~/.claude/settings.json` | Tested on synthetic profiles |
| **Freebuff (Desktop + CLI)** | `~/.AGENTS.md` | `~/.agents/skills/` (shared) | Not supported; portable `scripts/checkpoint.py` instead | Tested on synthetic profiles |
| **GitHub Copilot** | Plugin manifest | Via plugin dir | `copilot_hook.py` | Tested on synthetic profiles |
| **Antigravity** | `~/.gemini/GEMINI.md` | `~/.gemini/config/skills.json` | `agy_hook.py` | Tested on synthetic profiles |

Rules are merged between `<!-- YAP:START -->` and `<!-- YAP:END -->` markers. Unrelated settings in your files stay intact. See [docs/compatibility.md](docs/compatibility.md) for details.

### Repository layout

```text
yap/
  bootstrap.ps1            One-line Windows bootstrapper (elevates, downloads, finds Python, opens the menu)
  yap.ps1                  `yap` launcher for a local clone
  scripts/
    yap_tui.py             Terminal GUI (stdlib only): agents → options → about you → install → done
    yap.py                 `yap` command: menu, talk, signin, doctor, install, plan
    yap_setup.py           Agent app installs, sign-in checks, Obsidian/Bitwarden detection, streaming commands
    yap_onboard.py         Writes Rules/About me.md, updates BRAIN_CONTEXT.md, registers the Obsidian vault
    install_core.py        Transactional installer, rollback, uninstall
    checkpoint.py          Portable checkpoint save / restore-once CLI
    doctor.py              Health check (human + JSON)
    sanitize_report.py     Strict privacy and credential scanner
  core/                    Rules (with Brain path), 13 skills, Brain templates (About me, Passwords, when-stuck), checkpoint engine
  adapters/                Per-client metadata and hook bridges
  tests/                   Unit tests (install, rollback, uninstall, checkpoint, TUI, setup)
  demo/                    Original v0.1.0 launch reel assets (historical, under the old name)
  docs/                    Architecture, compatibility, quickstart, fresh-Windows test plan, evidence, privacy, troubleshooting
```

### Tests and checks

```bash
python -m unittest discover -s tests -v
python scripts/sanitize_report.py --repo . --strict
python scripts/install_core.py --dry-run --profile-root ./tmp-profile --clients codex,claude --brain markdown
```

For a manual end-to-end check on a clean Windows VM or fresh profile (UAC, winget installs, every menu screen, sign-in, Win+H, first-message memory), follow the [Fresh Windows Test Plan](docs/fresh-windows-test-plan.md).

Measured evidence and limitations from the earlier release live in [docs/evidence.md](docs/evidence.md).

### Upgrading from Agent Stack

Yap is the new name of the project previously published as **Agent Stack** (`arbhlabs/agent-stack`).
Re-running the one-line command cleans the old rule block and writes the new one. `yap uninstall` also reads old manifests and restores the original files. Your old `AgentStackBrain` or `AgentStackVault` folder is left untouched; copy any notes you want into the new `YapBrain` / `YapVault` folder.

## More docs

- [Quick Start](docs/quickstart.md) · [Architecture](docs/architecture.md) · [Compatibility](docs/compatibility.md)
- [Freebuff Setup](docs/freebuff.md) · [Fresh Windows Test Plan](docs/fresh-windows-test-plan.md) · [Evidence & Limitations](docs/evidence.md) · [Troubleshooting](docs/troubleshooting.md) · [Privacy](docs/privacy.md)
- [Contributing](CONTRIBUTING.md) · [Security](SECURITY.md) · [Changelog](CHANGELOG.md)
