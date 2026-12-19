# Evidence & Methodology

## Measured Antigravity Smoke Test (2026-12-19)

| Measurement | Value | Method |
|---|---:|---|
| Antigravity models detected | `8` (4 Helium + 4 Hydrogen effort variants) | Live CLI model inventory |
| Equivalent no-tool Helium Low smoke total (before plugin trim) | `31,202 tokens` | Single no-tool prompt turn |
| Equivalent no-tool Helium Low smoke total (after plugin trim) | `20,295 tokens` | Single no-tool prompt turn |
| Difference | `10,907 tokens` (~36% lower) | Derived from the two measurements above |

> **Important limitation:** This is **one measured smoke test** on a single Windows workstation with 12 unrelated plugins disabled. Your token usage will vary depending on installed plugins, prompts, model selection, and active skills. Agent Stack does not promise a universal percentage saving.

## Mechanics That Reduce Wasted Context
- **Lazy skill loading:** only concise skill descriptions are exposed upfront.
- **Compact rules:** `GLOBAL_RULES.md` and `BRAIN_CONTEXT.md` stay short and point to deeper notes on demand.
- **Local scripts first:** hashing, JSON checks, `ffprobe`, test suites, and sanitizing run locally before any model turn.
- **Restore-once checkpoints:** matching-session context is injected once instead of repeatedly re-reading raw transcripts.

## Automated Package Verification
Reproduce all local checks on any checkout:

```bash
python -m unittest discover -s tests -v
python scripts/sanitize_report.py --repo . --strict
python demo/scripts/overlap_check.py
python demo/scripts/check_caption_alignment.py
python demo/scripts/gate_video.py demo/out/agent_stack_launch.mp4
```

## Known Limitations
- macOS/Linux installer script (`install.sh`) delegates directly to Python `install_core.py`; Windows is the primary smoke-tested environment.
- Hook integration contracts evolve across AI client releases; if a client changes its hook schema, pass `--no-hooks` until the adapter is updated.
- Live token reduction depends on your local plugin count and prompt shape.
