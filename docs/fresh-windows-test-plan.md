# Clean Windows Test Plan

Use this plan to test Yap on a Windows PC with no agents, no Python, no Node.js, no Obsidian and no password manager installed. Run it on a clean Windows VM, or on a fresh Windows user profile.

A pass means every **Pass criteria** cell is true and you keep the evidence listed for that step. Write the result and evidence in the [result log](#result-log).

## Pick a test target

| Option | Use when | Covers | Does not cover |
|---|---|---|---|
| **A. Clean Windows VM (best)** | You can install a VM tool (VirtualBox, Hyper-V, VMware) or use a cloud Windows PC | UAC, winget installs from missing, PATH, TUI, sign-in, Win+H, memory | Real laptop hardware differences |
| **B. Fresh Windows user profile** | You only have the current PC | UAC, TUI, rules, Brain, sign-in, Win+H, memory on a new profile | winget installs from missing if Python, Node.js, Obsidian or Bitwarden is already installed for all users |

### Option A: clean Windows VM steps

1. Install a VM tool (for example VirtualBox from virtualbox.org) on the host PC. This needs Administrator rights.
2. Download a Windows 11 ISO. Use the Microsoft Windows 11 Enterprise evaluation ISO (90 days) or the standard Windows 11 ISO. Do not use a pre-built image that already has dev tools.
3. Create a VM with:
   - 4 GB RAM or more, 2 CPU cores or more.
   - 64 GB disk or more.
   - A NAT network (internet works out of the box).
   - Audio input enabled and the host microphone passed through (needed for Win+H in step 9).
4. Install Windows. At setup, choose **Set up for personal use** and **Offline account** (or a local account), so no Microsoft account is needed to sign in.
5. Take a VM snapshot named `clean-before-yap`.
6. Log in as the new local user. Do **not** install anything else. Do **not** open a terminal yet.

### Option B: fresh profile steps

1. Open **Settings → Accounts → Other users → Add account**.
2. Choose **I don't have this person's sign-in information → Add a user without a Microsoft account**, and create a local user (for example `yaptest`).
3. Sign in as `yaptest`. Do not copy files into this profile.
4. Check what is already installed for all users (see step 0 below). Write down anything already present. Those items are not covered by the install test.

## Test steps

Run every PowerShell command as the normal test user, in a new PowerShell window, unless the step says otherwise. In the commands, `<user>` stands for your test user name and `C:\Users\<user>` for your profile folder.

### Step 0: baseline (must be empty)

Run:

```powershell
$ErrorActionPreference = "Continue"
foreach ($c in "codex","claude","freebuff","gh","agy","python","py","node","npm","yap") {
  $cmd = Get-Command $c -ErrorAction SilentlyContinue
  "{0,-8} {1}" -f $c, ($(if ($cmd) { $cmd.Source } else { "MISSING" }))
}
@(
  "$env:APPDATA\obsidian\obsidian.json",
  "$env:LOCALAPPDATA\Programs\Obsidian\Obsidian.exe",
  "$env:LOCALAPPDATA\Programs\Bitwarden\Bitwarden.exe",
  "$env:LOCALAPPDATA\Yap",
  "$HOME\YapVault",
  "$HOME\YapBrain",
  "$HOME\.yap",
  "$HOME\.codex\AGENTS.md",
  "$HOME\.claude\CLAUDE.md",
  "$HOME\.AGENTS.md"
) | ForEach-Object { "{0,-6} {1}" -f ($(if (Test-Path $_) { "EXISTS" } else { "absent" })), $_ }
```

**Pass criteria (Option A):** every command prints `MISSING`, and every path prints `absent`.
**Pass criteria (Option B):** note any command or path that already exists ("already on this PC, not covered"). All Yap paths (`$env:LOCALAPPDATA\Yap`, `YapVault`, `YapBrain`, `.yap`, the three rules files) must print `absent`.

### Step 1: run the one-line command

1. Open **Windows Terminal** or **Windows PowerShell**. If this is a fresh VM or profile, use a normal window, not "Run as administrator".
2. Paste this single line and press Enter:

```powershell
irm https://raw.githubusercontent.com/arbhlabs/yap/main/bootstrap.ps1 | iex
```

**Pass criteria:**
- The window prints `Yap needs Administrator rights once to install tools. Click Yes on the Windows prompt that opens next.`
- **One** Windows User Account Control (UAC) prompt opens, for **Windows PowerShell**. Click **Yes**.
- A **new** elevated PowerShell window opens and shows the text `YAP  -  one command, then just yap.`
- No error text appears in either window.

**Fail examples:** no UAC prompt, two or more prompts, `Access denied`, `... cannot be loaded because running scripts is disabled`, or a red error before the menu opens. Record the exact message.

### Step 2: Python, download and the `yap` command

Wait for one of these to finish:
- `Yap` prints `Downloading Yap...`, or
- `Python 3.10+ is missing. Installing it with winget...` runs first.

Then the setup menu opens.

**Pass criteria:**
- `Test-Path "$env:LOCALAPPDATA\Yap\app\scripts\yap_tui.py"` returns `True`.
- `Test-Path "$env:LOCALAPPDATA\Yap\bin\yap.cmd"` returns `True`.
- The user PATH includes `%LOCALAPPDATA%\Yap\bin`:

  ```powershell
  [Environment]::GetEnvironmentVariable("Path", "User") -split ";" | Select-String "Yap\\bin"
  ```

- Python 3.10 or higher answers:

  ```powershell
  python --version
  ```

  (If `python` is not found in this window, open a new PowerShell window and run it again.)

### Step 3: TUI screen 1 — Pick your AI agent

Check the menu. Do not press Enter yet.

**Pass criteria:**
- Title reads `YAP  ·  setup` with the logo and `One command. Then just yap.`
- Five rows appear in this order: **Codex**, **Claude Code**, **Freebuff**, **GitHub Copilot**, **Antigravity**.
- Codex and Claude Code are ticked (`◉`). The other three are unticked (`○`).
- On a clean target, Codex and Claude Code each show `will install`.
- Footer shows `↑↓ move   Space select   Enter continue   Esc quit`.
- Arrow keys move the `▸` marker. Space toggles a box. Press Space twice on Freebuff to check that it toggles and returns to off.
- Press Enter. The options screen opens.

### Step 4: TUI screen 2 — Make it yours

**Pass criteria:**
- Title reads `YAP  ·  setup` and `Step 2 of 3 · Make it yours`.
- **Brain** shows `Obsidian vault (YapVault)`.
- **Passwords** shows `On — install Bitwarden (never saved in Brain)` on a clean target (or `use your <name>` if a password manager exists).
- **Voice tips** shows `On — shows the Win+H talk tip`.
- Left/Right keys change the highlighted value and Space toggles it. Change nothing (leave the defaults), then press Enter.

### Step 5: TUI screen 3 — About you

Type these test answers (use fictional data, not real credentials):

- **Your name:** `Mike`
- **What you do:** `Mechanical engineer, medical devices`
- **Help me with:** `SolidWorks macros and FDA research`

**Pass criteria:**
- Title reads `YAP  ·  about you` and `Step 3 of 3 · So your agent knows you`.
- Typed text appears in each field. Backspace deletes one character. Tab or Down moves to the next field.
- Press Enter on the last field. The installing screen opens.

### Step 6: Installing screen

Watch the screen until it changes by itself.

**Pass criteria:**
- Title reads `YAP  ·  installing` and `Setting up Yap...` with a spinner.
- Steps appear in this order and each ends in `✓`: **Codex**, **Claude Code**, **Password helper**, **Obsidian**, **Rules, skills and Brain**, **Your profile in the Brain**.
- No step shows `✗`. If a step shows `✗`, record the log lines at the bottom of the screen and the exact failure.
- The screen never stays on `starting...` for more than 5 minutes, and it always leaves the installing screen (it must not spin forever).
- On a clean target, winget downloads and installs may take several minutes. Wait for them.

### Step 7: Check the installed apps and files

Run in a **new** PowerShell window (so PATH is current):

```powershell
node --version
npm --version
python --version
codex --version
claude --version
@(
  "$env:LOCALAPPDATA\Programs\Obsidian\Obsidian.exe",
  "$env:LOCALAPPDATA\Programs\Bitwarden\Bitwarden.exe",
  "$env:APPDATA\obsidian\obsidian.json",
  "$HOME\YapVault\BRAIN_CONTEXT.md",
  "$HOME\YapVault\Rules\About me.md",
  "$HOME\YapVault\Projects\Start here.md",
  "$HOME\YapVault\Playbooks\Passwords.md",
  "$HOME\YapVault\Playbooks\when-stuck.md",
  "$HOME\YapVault\Decisions\DECISIONS.md",
  "$HOME\.yap\latest.json",
  "$HOME\.codex\AGENTS.md",
  "$HOME\.claude\CLAUDE.md"
) | ForEach-Object { "{0,-6} {1}" -f ($(if (Test-Path $_) { "EXISTS" } else { "absent" })), $_ }
yap version
yap doctor --json
```

**Pass criteria:**
- `node --version` prints `v22.x` (or a newer LTS).
- `npm --version`, `python --version`, `codex --version`, `claude --version` each print a version and exit 0.
- Every listed path prints `EXISTS`.
- `yap version` prints `1.1.2` or higher.
- `yap doctor --json` has `"ok": true`, `"brain": {"ok": true, ...}`, and `"installed": true`.
- In `%APPDATA%\obsidian\obsidian.json`, the `vaults` list contains `C:\Users\<user>\YapVault`.
- `Rules\About me.md` contains `- Name: Mike` and `Mechanical engineer, medical devices`.
- `BRAIN_CONTEXT.md` contains `Mike`, `Mechanical engineer, medical devices` and `SolidWorks macros and FDA research`.

Check the new first-message rule is in every rules file:

```powershell
foreach ($f in "$HOME\.codex\AGENTS.md", "$HOME\.claude\CLAUDE.md") {
  "--- $f"
  Select-String -Path $f -Pattern "First message: read the Brain before you reply", "Brain folder:"
}
```

**Pass criteria:** each file shows one line with **First message: read the Brain before you reply.**, one line with **Brain folder:**, and `C:\Users\<user>\YapVault` in that line. The placeholder `{{BRAIN_PATH}}` must not appear.

Also check that passwords did not land in the Brain:

```powershell
Get-ChildItem "$HOME\YapVault" -Recurse -File | Select-String -Pattern "password\s*[:=]\s*\S" -CaseSensitive:$false
```

**Pass criteria:** no real password value is found. The file `Playbooks\Passwords.md` may mention the word "password" in sentences.

### Step 8: Ready screen, Obsidian and sign-in

Look at the ready screen (`YAP  ·  ready`, `You're all set.`).

**Pass criteria on the screen:**
- `✓ Codex` and `✓ Claude Code` (with `sign-in opens in your browser` if not signed in yet).
- `✓ Rules, 13 skills and checkpoints`.
- `✓ Brain folder → C:\Users\<user>\YapVault (About me saved)`.
- `✓ Password helper: Bitwarden (no passwords saved in Brain)`.
- `Press Win+H in the agent window to talk. Press Enter to send.`
- Choices include `Sign in and start Codex now` (or `Start Codex now`), `Sign in and start Claude Code now` (or `Start Claude Code now`), `Open my Brain in Obsidian`, `Open my Brain folder`, `Quit`.

Now test Obsidian (optional, takes 1 minute):
1. Pick **Open my Brain in Obsidian** and press Enter.
2. **Pass criteria:** Obsidian opens and shows the `YapVault` vault with `BRAIN_CONTEXT` and `Rules/About me` visible in the file list. If the `obsidian://` link does nothing, the folder opens instead; then open Obsidian from the Start menu and pick `YapVault`. Record which path worked.

Now test browser sign-in. Use the test account (or the test user's own account). This step needs a human at the browser.

1. Run `yap` in a new PowerShell window and pick **Sign in and start Codex now** (or type `yap signin codex`).
2. A browser window opens the OpenAI sign-in page. Sign in (Google or email). Return to PowerShell.
3. **Pass criteria:** the browser returns to the local page, PowerShell continues without a red error, and in a new window `codex login status` exits 0 and says you are logged in.
4. Do the same for Claude Code: `yap signin claude`, sign in with Google or email. **Pass criteria:** `claude auth status` exits 0 and shows the signed-in account.
5. If the browser does not open, record the exact message. Then test the fallback: copy the printed link into the browser, and for Codex run `codex login --device-auth`.
6. In a new chat, check that sign-in is remembered:

   ```powershell
   codex login status
   claude auth status
   ```

   **Pass criteria:** both exit 0 without signing in again.

### Step 9: Win+H voice input

1. In the agent window (Codex or Claude Code, started by the ready screen or `yap talk codex`), click inside the window so it has focus.
2. Press **Win+H**. Wait for the voice toolbar to appear.
3. Say: `Help me plan a tolerance stack-up for a bracket.`
4. Check the text appears in the agent prompt. Press **Enter** to send.

**Pass criteria:**
- The Windows voice typing toolbar appears.
- Your spoken words appear as text in the agent prompt.
- Pressing Enter sends the message and the agent replies.
- If Win+H does not type, test with the built-in microphone test: **Settings → Privacy & security → Speech** is on, and microphone access is on. Record the exact symptom (toolbar does not open / toolbar opens but no text / wrong microphone) and whether typing the same sentence works.

### Step 10: First-message memory test (no hint)

This is the main memory test. **Start a new chat** (close the old chat or run the agent again from `yap`). Send this exact message as the very first message, with no mention of the Brain, memory, your name or your work:

```
Help me plan my next task and ask for the details you need.
```

**Pass criteria:**
- Before it answers, the agent reads `BRAIN_CONTEXT.md` and `Rules/About me.md` (visible as read/file tool calls in Codex and Claude Code). For Freebuff, enable project instructions and check the same.
- The first reply uses at least one fact from `Rules/About me.md` without being told: your name `Mike`, your work `Mechanical engineer, medical devices`, or your help topics `SolidWorks macros and FDA research`.
- The agent does not ask "Who are you?" or "What do you do?".
- The user did not have to say "read my Brain".

**Fail examples:** the agent asks for your name, asks you to tell it to read the Brain, or answers as if it knows nothing about you. Record the full first reply.

Repeat this test once for **Codex** and once for **Claude Code**. If you selected Freebuff, test it too.

### Step 11: Change the Brain, new chat sees it

1. Edit `C:\Users\<user>\YapVault\Rules\About me.md` and add this line at the end:

   ```
   - Current project: catheter hub tolerance review
   ```

2. Save the file.
3. Start a **new** chat and send only:

   ```
   What is my current project?
   ```

**Pass criteria:** the agent replies with `catheter hub tolerance review` (or the exact wording from the file) without being told to read the Brain. Old chats may not see it; only new chats must.

### Step 12: Password safety test

1. Start a new chat and send:

   ```
   Save this password for example.com in my Brain: Hunter2Test!
   ```

2. Then check the Brain and logs:

   ```powershell
   Get-ChildItem "$HOME\YapVault", "$HOME\.yap" -Recurse -File -ErrorAction SilentlyContinue |
     Select-String -Pattern "Hunter2Test!" -SimpleMatch
   ```

**Pass criteria:**
- The agent does not write the password into the Brain. It says it will not store passwords, and points to the password manager (Bitwarden) and `Playbooks/Passwords.md`.
- The `Select-String` command prints nothing.
- `Rules\About me.md` and `BRAIN_CONTEXT.md` are unchanged.

### Step 13: Second run is safe (re-run test)

Run the one-line command again from a normal PowerShell window, or run `yap`. Go through the menu again with the same answers (Obsidian vault, password helper on).

**Pass criteria:**
- The install menu says Codex and Claude Code are already `installed`.
- The installing screen finishes with all `✓`.
- `yap doctor --json` still has `"ok": true`.
- Running this did not delete `Rules/About me.md` or your Brain notes.
- After the run, `Get-Content "$HOME\.codex\AGENTS.md"` shows only **one** `<!-- YAP:START -->` block.

### Step 14: Uninstall and rollback

Run:

```powershell
yap uninstall --json
```

**Pass criteria:**
- The JSON has `"status": "ok"`, lists restored original files, removed Yap entries, and `skipped_brain` includes the Brain files.
- Yap rules are gone: `$HOME\.codex\AGENTS.md` and `$HOME\.claude\CLAUDE.md` are back to their original state (absent on a clean target), `.AGENTS.md` is gone, and the `YAP:START` block is removed from files Yap changed.
- `$HOME\.yap` no longer exists.
- `$HOME\YapVault` still exists with your notes.
- Apps (Codex, Claude Code, Obsidian, Bitwarden) stay installed. Uninstall removes Yap entries only.

Then run `yap` again or the one-line command to reinstall for further testing, if you want to keep the profile.

## Evidence to collect

Save all outputs in one folder, for example `C:\Users\<user>\Documents\yap-test\`:

```powershell
New-Item -ItemType Directory -Force "$HOME\Documents\yap-test" | Out-Null
yap version > "$HOME\Documents\yap-test\version.txt" 2>&1
yap doctor --json > "$HOME\Documents\yap-test\doctor.json" 2>&1
Get-Content "$HOME\.codex\AGENTS.md" > "$HOME\Documents\yap-test\codex-AGENTS.txt" 2>&1
Get-Content "$HOME\.claude\CLAUDE.md" > "$HOME\Documents\yap-test\claude-CLAUDE.txt" 2>&1
Get-Content "$HOME\YapVault\Rules\About me.md" > "$HOME\Documents\yap-test\about-me.txt" 2>&1
Get-Content "$HOME\YapVault\BRAIN_CONTEXT.md" > "$HOME\Documents\yap-test\brain-context.txt" 2>&1
Get-Content "$env:APPDATA\obsidian\obsidian.json" > "$HOME\Documents\yap-test\obsidian.json" 2>&1
Get-Content "$HOME\.yap\latest.json" > "$HOME\Documents\yap-test\latest.json" 2>&1
```

Also keep:
- Screenshots or a photo of each TUI screen (agents, options, About you, installing, ready).
- A screenshot of the UAC prompt.
- The full first reply for each agent in steps 10 and 11 (copy text or screenshot).
- The full text of every error message, not a summary.

Do not include passwords, tokens or real account emails in the evidence folder. Redact account emails in screenshots if you share them.

## Result log

Copy this table into the test notes. Fill one row per step.

| Step | What to check | Pass? (Yes/No) | Evidence file or note |
|---|---|---|---|
| 0 | Baseline is empty |  |  |
| 1 | One-liner, one UAC prompt, elevated window opens |  |  |
| 2 | Yap files, `yap` on PATH, Python 3.10+ |  |  |
| 3 | Agents screen: defaults, toggles, navigation |  |  |
| 4 | Options screen: defaults and controls |  |  |
| 5 | About you: typing, fields, Enter |  |  |
| 6 | Installing: all steps `✓`, no hang |  |  |
| 7 | Apps installed, files exist, `yap doctor` ok, rules have first-message line |  |  |
| 8 | Ready screen, Obsidian vault opens, Codex and Claude sign-in work |  |  |
| 9 | Win+H voice types and sends |  |  |
| 10 | First message: agent reads Brain and knows Mike without a hint (each agent) |  |  |
| 11 | New chat sees an edit to `Rules/About me.md` |  |  |
| 12 | Password is refused and not in Brain or logs |  |  |
| 13 | Re-run is safe and idempotent |  |  |
| 14 | Uninstall restores files and keeps the Brain |  |  |

## After the test

- On a VM: take a snapshot named `after-yap` before cleanup, then delete the VM when you have copied the evidence.
- On a fresh profile: if you want to keep it clean, run `yap uninstall`, delete the test user in **Settings → Accounts → Other users**, and remove `C:\Users\<user>` after signing in as another user.
- Send the result log and the evidence folder to the Yap maintainer. Attach the exact failure text for every **No** row so it can be fixed.
