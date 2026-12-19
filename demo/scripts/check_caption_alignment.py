#!/usr/bin/env python3
"""Verify caption alignment across word_timings.json, timeline.json, and SRT."""

from __future__ import annotations

import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
TIMELINE = ROOT / "remotion" / "src" / "timeline.json"
WORDS = OUT / "word_timings.json"
SRT = OUT / "agent_stack_launch.srt"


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
    checks.append(("caption count matches SRT", len(caps) == len(srt) and len(caps) > 0))

    # Word text match
    cap_words = " ".join(c["text"] for c in caps).split()
    src_words = [w["word"] for w in wd["words"]]
    checks.append(("all spoken words represented", cap_words == src_words))

    # Monotonic non-overlapping timestamps
    mono_ok = True
    prev_end = -0.01
    for c in caps:
        s, e = float(c["start"]), float(c["end"])
        if s < prev_end or e <= s:
            mono_ok = False
        prev_end = e
    checks.append(("monotonic non-overlapping captions", mono_ok))

    # First word starts at frame 0 window
    checks.append(("voice starts within 0.15s", float(caps[0]["start"]) <= 0.15))

    # End hold >= 2.5s
    hold = float(tl["total"]) - float(caps[-1]["end"])
    checks.append((f"end hold {hold:.2f}s >= 2.5s", hold >= 2.5))

    # Duration inside 25..35s
    checks.append((f"total {tl['total']}s in 25..35s", 25.0 <= float(tl["total"]) <= 35.0))

    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    passed = sum(1 for _, ok in checks if ok)
    print(f"caption_alignment: {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
