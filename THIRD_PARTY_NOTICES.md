# Third-Party Notices

All code, rules, skills, documentation, vector graphics, and audio assets in `arbhlabs/agent-stack` are original implementations created for this release under the MIT License, except where standard open-source runtime tools are referenced as dependencies.

## Referenced Runtime Tools (Not Bundled)

- **Python** (PSF License) — runs installer, checkpoint engine, doctor, sanitizer, and test suite.
- **Node.js & npm** (MIT) — used only for rendering the optional launch reel in `demo/remotion/`.
- **Remotion** (Remotion License) — used only in `demo/remotion/` to render the original launch video.
- **FFmpeg / FFprobe** (LGPL/GPL depending on build) — used only for media inspection and encoding in `demo/scripts/`.
- **Edge TTS** (`edge-tts`, GPL-3.0 / Microsoft Edge Read Aloud service) — optional local CLI tool referenced for generating voiceover audio locally when no other licensed voice session is available.

## Trademark Disclaimer

Agent Stack is an independent open-source project and is **not affiliated with, endorsed by, or sponsored by** Anthropic (Claude / Claude Code), OpenAI (Codex), GitHub (Copilot), Google (Antigravity / Gemini), or Obsidian (Dynalist Inc.). Product names are used solely to describe interoperability.

## Original Content Note

Portable skills under `core/skills/` are original, sanitized rewrites of common agent-engineering patterns (planning, verification, debugging, code review, brief writing, design direction, motion graphics, copy hygiene, and rights-safe sourcing). No third-party skill text with unknown provenance is bundled.
