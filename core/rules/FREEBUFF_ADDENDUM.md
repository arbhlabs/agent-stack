<!-- AGENT-STACK:FREEBUFF:START -->
## Freebuff checkpoint and resume

- Freebuff has no user-configurable context threshold. It compacts automatically near 80% of the selected model context window, and `/compact` shortens a chat manually. Keep `AGENTS.md` short (limit: 64,000 characters).
- Before `/compact`, handoff, or ending work, save a concise checkpoint with `scripts/checkpoint.py save` (goal, decisions, changed files, test results, next steps).
- When continuing in a new session, run `scripts/checkpoint.py restore` once and re-read changed files before editing.
- In Freebuff Desktop, enable project instructions in Settings before relying on a project `AGENTS.md`.
<!-- AGENT-STACK:FREEBUFF:END -->
