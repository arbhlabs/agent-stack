# Troubleshooting

## "yap" is not recognized after install
Open a **new** PowerShell window. The installer adds `%LOCALAPPDATA%\Yap\bin` to your user PATH, and open windows do not see the change. You can also run the menu directly:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\Yap\app\yap.ps1"
```

## The one-line command is blocked or shows a red error
Run PowerShell as a normal user and paste the line again:

```powershell
irm https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.ps1 | iex
```

If your network blocks raw.githubusercontent.com, download the repository ZIP from GitHub, extract it, and run `.\yap.ps1` from the extracted folder. Yap only downloads from GitHub, npm and winget.

## Python or Node.js install fails
The bootstrapper installs Python 3.10+ with `winget install -e --id Python.Python.3.12 --silent` (with Administrator rights). The menu installs Node.js LTS with `winget install -e --id OpenJS.NodeJS.LTS`. If winget is missing, install Python from python.org and Node.js from nodejs.org, then run the one-line command again.

## Sign-in: the browser does not open, or shows a code
- **Codex:** run `yap signin codex` (or `codex login`). If no browser opens, copy the link printed in PowerShell into your browser. On a machine without a browser, run `codex login --device-auth` and enter the code shown on your phone.
- **Claude Code:** run `yap signin claude` (or `claude auth login`). If the browser shows a code instead of returning, paste the code into PowerShell at the "Paste code here" prompt.
- Both sign-in pages accept **Google sign-in** in the browser.
- To check: `codex login status` or `claude auth status` (`--text` for a readable summary).

## The agent does not remember me
1. Open your Brain folder (`YapBrain` or `YapVault`) and check `Rules/About me.md` has your name and work.
2. Check `BRAIN_CONTEXT.md` has your "About me" and "Active focus" lines.
3. Check your agent's rules file (`~/.codex/AGENTS.md`, `~/.claude/CLAUDE.md`, `~/.AGENTS.md`) has a **First message: read the Brain before you reply.** line and a **Brain folder:** line with the correct path. If not, run the one-line command again or `yap` and install again.
4. Start a **new chat**. Old chats keep old context and may still use old rules.

## Obsidian did not open or does not show the vault
Open Obsidian from the Start menu. If `YapVault` is not in the vault list, choose **Open folder as vault** and pick `C:\Users\<you>\YapVault`. Yap registers the vault in `%APPDATA%\obsidian\obsidian.json` and keeps a one-time backup at `obsidian.json.yap-backup`. You can also pick **Open my Brain folder** on the ready screen and open the folder as a vault once.

## Bitwarden did not install
The ready screen shows a warning if winget could not install Bitwarden. Install it from https://bitwarden.com/download/ and create a free account. Yap never stores passwords in the Brain either way.

## Win+H does nothing
Click inside the agent window first so it has keyboard focus, then press **Win+H**. Make sure a microphone is connected and allowed in **Settings → Privacy & security → Speech**. On Windows 11 you can also turn on **Settings → Accessibility → Voice access**. Typing still works without voice.

## The agent is stuck or gives a wrong answer
See [When the agent is stuck](../README.md#when-the-agent-gets-stuck) or open `Playbooks/when-stuck.md` in your Brain folder. Start a new chat, ask for a summary, and switch models if it fails twice.

## Malformed JSON error during install
The installer refuses to overwrite broken JSON files and prints the exact path (for example, `Malformed JSON in ...settings.json`). Fix the JSON syntax and re-run.

## Running without hooks
If a client version rejects lifecycle hooks or you prefer rules and skills only:

```powershell
.\install.ps1 -NoHooks
```

## Restoring a previous config
Every change writes a backup and SHA-256 manifest to `~/.yap/manifests/`. Roll back any specific run with:

```powershell
.\install.ps1 -Rollback "$HOME\.yap\manifests\<timestamp>.json"
```

Rollback keeps your Brain folder.

## Freebuff does not read my project `AGENTS.md`
Freebuff Desktop turns project instructions off by default. Enable project instructions in Desktop settings, then confirm the file is at the project root and shorter than 64,000 characters. Desktop reads project root `AGENTS.md`; the CLI/SDK also reads home `~/.AGENTS.md`.

## Freebuff compaction or checkpoint issues
Freebuff has no custom auto-compaction threshold key; it compacts near 80% of the selected model context window. Use `/compact` for a manual pass and `python scripts/checkpoint.py save` / `restore` for portable handoff. Freebuff SDK hooks are unsupported, so Yap installs no hooks there.

## `doctor` reports WARN
Run `python scripts/doctor.py --json` to inspect each client path and see which file or key is missing. If you upgraded from Agent Stack, re-run install so the old marker block is replaced with the new one.
