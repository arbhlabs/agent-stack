# Contributing

Contributions are welcome!

## Ground Rules

1. Keep `core/` client-neutral. Client-specific logic belongs in `adapters/<client>/`.
2. Never add personal paths, credentials, tokens, or private workflow data.
3. Preserve unrelated user configuration in all installer and adapter code.
4. Every behavior change needs an automated test under `tests/`.
5. Run the local verification commands before opening a pull request:

```bash
python -m unittest discover -s tests -v
python scripts/sanitize_report.py --repo . --strict
```

## Skill Contributions

Public skills in `core/skills/` must be generic, self-contained, and useful without any private account, device, or proprietary backend. Document any third-party inspiration or license in `THIRD_PARTY_NOTICES.md`.
