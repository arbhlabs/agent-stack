#!/usr/bin/env python3
"""Verify caption alignment for the 948-frame Agent Stack reel v2."""

from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
TIMELINE = ROOT / "remotion" / "src" / "timeline.json"
WORDS = OUT / "word_timings.json"
SRT = OUT / "agent_stack_reel_v2.srt"


def parse_srt(path: pathlib.Path) -> list[tuple[float, float, str]]:
    text = path.read_text(encoding="utf-8").strip()
    blocks = re.split(r"\r?\n\r?\n", text) if text else []
    parsed: list[tuple[float, float, str]] = []
    pat = re.compile(r"(\d\d):(\d\d):(\d\d),(\d\d\d)\s*-->\s*(\d\d):(\d\d):(\d\d),(\d\d\d)")
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 3:
            continue
        m = pat.match(lines[1])
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        parsed.append((s, e, " ".join(lines[2:])))
    return parsed


def main() -> int:
    tl = json.loads(TIMELINE.read_text(encoding="utf-8"))
    wd = json.loads(WORDS.read_text(encoding="utf-8"))
    srt = parse_srt(SRT)
    caps = tl["captions"]

    checks: list[tuple[str, bool]] = []
    checks.append(("caption count matches SRT", len(caps) == len(srt) and len(caps) == 8))

    # Monotonic non-overlapping captions
    mono_ok = True
    prev_end = -0.01
    for c in caps:
        s, e = float(c["start"]), float(c["end"])
        if s < prev_end or e <= s:
            mono_ok = False
        prev_end = e
    checks.append(("monotonic non-overlapping captions", mono_ok))

    # Cue alignment within 250ms of beat start
    beat_map = {b["beat"]: float(b["start"]) for b in wd["beats"]}
    drift_ok = all(abs(float(c["start"]) - beat_map[c["beat"]]) <= 0.25 for c in caps)
    checks.append(("phrase cues within 250ms of beat start", drift_ok))

    # First phoneme starts near frame 0
    checks.append(("voice starts within 0.15s", float(caps[0]["start"]) <= 0.15))

    # Duration is 948f / 31.600s
    checks.append(("948-frame composition", int(tl.get("durationInFrames", 0)) == 948))
    checks.append(("exact Mr Popular source window", abs(float(tl["source_window"]["length_s"]) - 31.579) < 0.005))

    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    passed = sum(1 for _, ok in checks if ok)
    print(f"caption_alignment: {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
