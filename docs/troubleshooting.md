# Troubleshooting

## Malformed JSON error during install
The installer refuses to overwrite broken JSON files and prints the exact path (for example, `Malformed JSON in ...settings.json`). Fix the JSON syntax and re-run the installer.

## Running without hooks
If a client version rejects lifecycle hooks or you prefer rules and skills only:

```powershell
.\install.ps1 -NoHooks
```

## Restoring a previous config
Every change writes a backup and SHA-256 manifest to `~/.agent-stack/manifests/`. Roll back any specific run with:

```powershell
.\install.ps1 -Rollback "$HOME\.agent-stack\manifests\<timestamp>.json"
```

## Freebuff does not read my project `AGENTS.md`
Freebuff Desktop turns project instructions off by default. Enable project instructions in Desktop settings, then confirm the file is at the project root and shorter than 64,000 characters. Desktop reads project root `AGENTS.md`; the CLI/SDK also reads home `~/.AGENTS.md`.

## Freebuff compaction or checkpoint issues
Freebuff has no custom auto-compaction threshold key; it compacts near 80% of the selected model context window. Use `/compact` for a manual pass and `python scripts/checkpoint.py save` / `restore` for portable handoff. Freebuff SDK hooks are unsupported, so Agent Stack installs no hooks there.

## `doctor` reports WARN
Run `python scripts/doctor.py --json` to inspect each client path and see which file or key is missing.
