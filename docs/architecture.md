# Architecture

Agent Stack separates client-neutral logic from small client adapters:

```text
agent-stack/
  core/
    checkpoint_engine.py   # Locking, atomic writes, secret redaction, restore-once
    rules/GLOBAL_RULES.md  # Compact cross-client rule block
    skills/                # 12 portable lazy-loaded skills
    brain/                 # Plain Markdown + Obsidian-ready templates
    templates/             # Bounded job brief & result templates
  adapters/
    claude/                # Claude Code metadata
    codex/                 # Codex metadata
    copilot/               # Copilot plugin manifest + hook bridge
    antigravity/           # Antigravity model policy + hook bridge
  scripts/
    install_core.py        # Transactional installer, rollback, uninstall
    doctor.py              # Profile health check (human + JSON)
    sanitize_report.py     # Strict privacy/credential scanner
  demo/                    # Remotion launch reel, SRT captions, QA gates
```

## Design Principles
1. **No destructive edits:** Markdown rules are merged inside `AGENT-STACK` comment markers. JSON configs are parsed and merged structurally; malformed JSON aborts safely and names the file.
2. **Atomic & locked state:** Shared checkpoint and manifest files use lockfiles and temp-file replacement.
3. **SHA-256 rollback manifests:** Every modified file is backed up under `~/.agent-stack/backups/<timestamp>/` before writing.
4. **Restore-once checkpoints:** A saved checkpoint is injected into the next matching `SessionStart` once (`generation > restored_generation`) and never bleeds into a different session.
5. **Private skills stay external:** `--private-skills` lets users wire their own local folder without shipping personal workflows in the public repo.
