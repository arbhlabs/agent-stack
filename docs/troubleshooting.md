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

## `doctor` reports WARN
Run `python scripts/doctor.py --json` to inspect each client path and see which file or key is missing.
