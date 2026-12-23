# Agent Stack

One installer for shared AI-agent skills, memory, checkpoints, and guardrails across **Claude Code**, **Codex**, **GitHub Copilot**, and **Antigravity**.

![Agent Stack launch reel poster](docs/assets/poster.png)

> Watch the 30-second launch reel in the [v0.1.0 release](https://github.com/arbhlabs/agent-stack/releases/tag/v0.1.0) or in `demo/out/agent_stack_launch.mp4`.

## Measured Evidence (One Smoke Test)

| Metric | Observed | Notes |
|---|---:|---|
| Antigravity no-tool Helium Low smoke total (before plugin trim) | `31,202 tokens` | 2026-12-19, single smoke run |
| Antigravity no-tool Helium Low smoke total (after plugin trim) | `20,295 tokens` | 2026-12-19, single smoke run |
| Difference | **`10,907 fewer tokens` (~36% lower)** | One measured smoke test, not a universal guarantee |
| Antigravity models detected | `8` (4 Helium + 4 Hydrogen effort variants) | Verified via live CLI inventory |

See [docs/evidence.md](docs/evidence.md) for methodology, reproduction commands, and limitations.

## Install with your AI agent

Copy this prompt into Codex, Freebuff, OpenCode, or another coding agent with terminal access.

```text
Install Agent Stack from https://github.com/arbhlabs/agent-stack for my current environment. Detect my OS and agent. Clone it to a persistent local folder if it is not already present; preserve existing files and use the repository's installer. Preview with dry-run first, then install with automatic client detection and a Markdown Brain (use Obsidian if I already use it). On Windows use install.ps1; on macOS/Linux use install.sh. Run the repository's doctor check and report what actually installed. If my agent is unsupported, explain that clearly and use the provided portable rules and skills only if compatible, preserving my existing configuration. Do not change models, expose secrets, or overwrite unrelated settings.
```

The installer manages the clients listed below. Other agents may need manual integration. Keep the cloned folder because installed hooks can reference it.

## Three-Step Quick Start

### Windows (PowerShell)

```powershell
# 1. Preview changes without touching your files
.\install.ps1 -DryRun -Brain obsidian -Clients auto

# 2. Install into detected clients (creates timestamped backups first)
.\install.ps1 -Brain obsidian -Clients auto

# 3. Verify health
.\scripts\doctor.ps1
```

### macOS / Linux

```bash
# 1. Preview changes
./install.sh --dry-run --brain markdown --clients auto

# 2. Install
./install.sh --brain markdown --clients auto

# 3. Verify health
python3 scripts/doctor.py
```

No administrator/root privileges are required. Use `--brain markdown` (default) if you do not use Obsidian, or `--brain none` to skip creating a Brain folder.

## What Gets Installed

- **Compact global rules (`core/rules/`)** merged safely between `<!-- AGENT-STACK:START -->` and `<!-- AGENT-STACK:END -->` markers so unrelated settings stay intact.
- **12 portable skills (`core/skills/`)** loaded lazily by description: `scope-and-brief`, `concise-plan`, `model-usage-truth`, `verify-before-done`, `systematic-debug`, `code-review-guard`, `motion-design`, `short-video-captions`, `design-direction`, `visual-qa-check`, `clean-copy`, and `safe-sourcing`.
- **Portable Brain vault (`core/brain/`)** with `BRAIN_CONTEXT.md`, `START_HERE.md`, `Daily/`, `Decisions/`, `Projects/`, `Rules/`, `Playbooks/`, and `Jobs/`. Works in **Obsidian** or plain Markdown.
- **Restore-once checkpoints (`core/checkpoint_engine.py`)** with file locking, atomic writes, and secret redaction.
- **Optional private skills (`--private-skills <path>`)**: point the installer at your own external folder. Agent Stack ships **zero** private skills or personal scorecards.
- **Safe lifecycle**: `--dry-run`, `doctor --json`, idempotent re-installs, timestamped SHA-256 rollback manifests, and ownership-scoped `--uninstall` (never deletes your Brain).

## Compatibility Matrix

| Client | Rules | Lazy Skills | Lifecycle Hooks | Status |
|---|---|---|---|---|
| **Claude Code** | `.claude/CLAUDE.md` | `.claude/skills/` | Optional hook entry in `.claude/settings.json` | Tested on synthetic profiles |
| **Codex** | `.codex/AGENTS.md` | `.agents/skills/` | N/A | Tested on synthetic profiles |
| **GitHub Copilot** | Plugin manifest | Via plugin dir | `copilot_hook.py` | Tested on synthetic profiles |
| **Antigravity** | `.gemini/GEMINI.md` | `.gemini/config/skills.json` | `.gemini/config/hooks.json` + `agy_hook.py` | Tested on synthetic profiles & native hook contract |

See [docs/compatibility.md](docs/compatibility.md) for full details.

## Uninstall & Rollback

```powershell
# Remove only Agent Stack-owned entries (restores backed-up originals, keeps your Brain)
.\scripts\uninstall.ps1

# Or roll back a specific manifest
.\install.ps1 -Rollback "$HOME\.agent-stack\manifests\<timestamp>.json"
```

## Documentation

- [Quick Start](docs/quickstart.md)
- [Architecture](docs/architecture.md)
- [Compatibility](docs/compatibility.md)
- [Evidence & Limitations](docs/evidence.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Privacy](docs/privacy.md)

## Disclaimer

Agent Stack is an independent open-source project under the [MIT License](LICENSE). It is **not affiliated with, endorsed by, or sponsored by** Anthropic, OpenAI, GitHub, Google, or Obsidian.
