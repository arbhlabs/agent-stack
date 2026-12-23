# Privacy

- Agent Stack runs **100% locally**. It collects zero telemetry and sends zero network requests during install, doctor, or uninstall.
- Checkpoints redact common API key, bearer token, and password patterns before writing to disk.
- Private workflows and personal skills belong in an external directory passed via `--private-skills <path>` and are never copied into this repository.
- Freebuff login state, chat history, and project data live outside Agent Stack (`~/.config/manicode`, `~/.config/freebuff-desktop`, project `.freebuff/`) and are never modified or packaged.
- Freebuff model rows can use data for AI training. Check the note on the model row before using private code; see [freebuff.md](freebuff.md).
- Run `python scripts/sanitize_report.py --repo . --strict` to verify any fork or pull request stays free of private paths and credentials.
