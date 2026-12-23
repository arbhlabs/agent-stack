# Privacy

- Yap has **no server, no account and no telemetry**. The installer and `doctor` only touch local files, plus the downloads you asked for: the Yap archive from GitHub, agent packages from npm, and Python/Node.js from winget when missing.
- Checkpoints redact common API key, bearer token, and password patterns before writing to disk.
- Private workflows and personal skills belong in an external directory passed via `--private-skills <path>` and are never copied into this repository.
- Freebuff login state, chat history, and project data live outside Yap (`~/.config/manicode`, `~/.config/freebuff-desktop`, project `.freebuff/`) and are never modified or packaged. The same applies to Codex and Claude Code login state. Yap never reads or stores credentials.
- Freebuff model rows can use data for AI training. Check the note on the model row before using private code; see [freebuff.md](freebuff.md). Check the data settings of Codex and Claude Code too.
- Do not put patient data, passwords or keys in the Brain folder.
- Run `python scripts/sanitize_report.py --repo . --strict` to verify any fork or pull request stays free of private paths and credentials.
