#!/usr/bin/env python3
"""Build 948-frame timeline.json and sparse phrase SRT captions from word_timings.json."""

from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
REMOTION_SRC = ROOT / "remotion" / "src"
REMOTION_SRC.mkdir(parents=True, exist_ok=True)

FPS = 30
FRAMES = 948
TOTAL_S = 31.600  # 948 / 30
SOURCE_START = 45.720090
SOURCE_END = 77.299090

# Exact measured markers from REEL-MR-POPULAR-RESEARCH.md
MARKERS = {
    "hook": 0,
    "setup_1": 82,
    "setup_2": 164,
    "setup_3": 245,
    "setup_4": 327,
    "backspin_1_start": 400,
    "impact_1": 429,
    "echo": 491,
    "scope_wipe": 573,
    "dominant_impact": 654,
    "mechanism_match": 736,
    "stutter": 818,
    "texture_hold": 859,
    "backspin_2_start": 900,
    "terminal_impact": 920,
    "loop_end": 947,
}

# Clean sparse display captions (not duplicating raw spoken numbers verbatim with clutter)
CAPTION_SPECS = [
    ("hook", "Why did the same Antigravity request\nuse 10,907 fewer tokens?", "10,907 fewer tokens"),
    ("problem", "Four AI tools kept reloading\nthe same instructions.", "same instructions"),
    ("partial_payoff", "One shared brain —\nbut that’s not the token answer.", "not the token answer"),
    ("reopen", "Same task.\nDifferent startup context.", "Different startup context"),
    ("proof", "One Windows no-tool test:\n31,202 → 20,295 tokens (12 plugins off).", "31,202 → 20,295"),
    ("mechanism", "Matched skills load. Rules point deeper.\nCheckpoints restore once.", "Checkpoints restore once"),
    ("doctor", "Checks itself.\nRestores your originals.", "Restores your originals"),
    ("cta", "Agent Stack.\nYour workflow follows.", "Your workflow follows"),
]


def fmt_srt_time(seconds: float) -> str:
    ms = int(round(max(0.0, seconds) * 1000))
    hh = ms // 3_600_000
    ms %= 3_600_000
    mm = ms // 60_000
    ms %= 60_000
    ss = ms // 1000
    ms %= 1000
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def main() -> int:
    data = json.loads((OUT / "word_timings.json").read_text(encoding="utf-8"))
    beats = {b["beat"]: b for b in data["beats"]}
    words = data["words"]

    captions: list[dict[str, object]] = []
    for beat_id, display_text, highlight in CAPTION_SPECS:
        b = beats[beat_id]
        start = round(float(b["start"]), 3)
        end = round(min(TOTAL_S - 0.12, float(b["end"]) + 0.08), 3)
        captions.append(
            {
                "beat": beat_id,
                "start": start,
                "end": end,
                "text": display_text,
                "highlight": highlight,
            }
        )

    # Ensure strictly monotonic non-overlapping cues
    for i in range(len(captions) - 1):
        nxt_start = float(captions[i + 1]["start"])
        if float(captions[i]["end"]) > nxt_start - 0.05:
            captions[i]["end"] = round(max(float(captions[i]["start"]) + 0.1, nxt_start - 0.05), 3)

    timeline = {
        "fps": FPS,
        "width": 1080,
        "height": 1920,
        "durationInFrames": FRAMES,
        "total": TOTAL_S,
        "source_window": {
            "start_s": SOURCE_START,
            "end_s": SOURCE_END,
            "length_s": round(SOURCE_END - SOURCE_START, 6),
        },
        "markers": MARKERS,
        "beats": data["beats"],
        "captions": captions,
        "words": words,
    }

    (REMOTION_SRC / "timeline.json").write_text(json.dumps(timeline, indent=2) + "\n", encoding="utf-8")

    srt_lines: list[str] = []
    for idx, c in enumerate(captions, start=1):
        srt_lines.append(str(idx))
        srt_lines.append(f"{fmt_srt_time(float(c['start']))} --> {fmt_srt_time(float(c['end']))}")
        srt_lines.append(str(c["text"]).replace("\n", " "))
        srt_lines.append("")
    (OUT / "agent_stack_reel_v2.srt").write_text("\n".join(srt_lines), encoding="utf-8")

    print(f"build_timeline v2: OK ({FRAMES}f / {TOTAL_S:.3f}s, {len(captions)} phrase captions)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
