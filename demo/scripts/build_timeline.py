#!/usr/bin/env python3
"""Build timeline.json and SRT captions from word_timings.json."""

from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
REMOTION_SRC = ROOT / "remotion" / "src"
REMOTION_SRC.mkdir(parents=True, exist_ok=True)


def fmt_srt_time(seconds: float) -> str:
    ms = int(round(max(0.0, seconds) * 1000))
    hh = ms // 3_600_000
    ms %= 3_600_000
    mm = ms // 60_000
    ms %= 60_000
    ss = ms // 1000
    ms %= 1000
    return f"{hh:02d}:{mm:02d}:{ss:02d},{ms:03d}"


def chunk_words(words: list[dict[str, object]], max_words: int = 4, max_chars: int = 28) -> list[dict[str, object]]:
    captions: list[dict[str, object]] = []
    buf: list[dict[str, object]] = []
    for w in words:
        text = str(w["word"]).strip()
        if not text:
            continue
        candidate = " ".join([str(x["word"]) for x in buf] + [text])
        prev_end = float(buf[-1]["end"]) if buf else float(w["start"])
        gap = float(w["start"]) - prev_end
        if buf and (len(buf) >= max_words or len(candidate) > max_chars or gap > 0.35):
            captions.append(
                {
                    "text": " ".join(str(x["word"]) for x in buf),
                    "start": round(float(buf[0]["start"]), 3),
                    "end": round(float(buf[-1]["end"]), 3),
                }
            )
            buf = []
        buf.append(w)
    if buf:
        captions.append(
            {
                "text": " ".join(str(x["word"]) for x in buf),
                "start": round(float(buf[0]["start"]), 3),
                "end": round(float(buf[-1]["end"]), 3),
            }
        )
    # Prevent consecutive captions from touching/overlapping
    for i in range(len(captions) - 1):
        nxt_start = float(captions[i + 1]["start"])
        if float(captions[i]["end"]) > nxt_start - 0.02:
            captions[i]["end"] = round(max(float(captions[i]["start"]) + 0.05, nxt_start - 0.02), 3)
    return captions


def main() -> int:
    data = json.loads((OUT / "word_timings.json").read_text(encoding="utf-8"))
    words = data["words"]
    vo_duration = float(data["vo_duration"])
    # Hold final end-card for at least 3.0 s after voice ends; clamp total in 25..35 s.
    total = round(max(25.0, min(35.0, vo_duration + 3.4)), 2)

    captions = chunk_words(words)

    timeline = {
        "fps": 30,
        "width": 1080,
        "height": 1920,
        "total": total,
        "vo_duration": vo_duration,
        "scenes": {
            "messy_end": 2.4,
            "install_end": 6.4,
            "brain_end": 10.2,
            "metric_end": 15.2,
            "doctor_end": 19.6,
            "sanitizer_end": min(total - 3.6, 23.2),
        },
        "drop_time": 10.2,
        "words": words,
        "captions": captions,
    }

    (REMOTION_SRC / "timeline.json").write_text(json.dumps(timeline, indent=2) + "\n", encoding="utf-8")

    srt_lines: list[str] = []
    for idx, cap in enumerate(captions, start=1):
        srt_lines.append(str(idx))
        srt_lines.append(f"{fmt_srt_time(float(cap['start']))} --> {fmt_srt_time(float(cap['end']))}")
        srt_lines.append(str(cap["text"]))
        srt_lines.append("")
    (OUT / "agent_stack_launch.srt").write_text("\n".join(srt_lines), encoding="utf-8")

    print(f"build_timeline: OK (total={total:.2f}s, vo={vo_duration:.2f}s, captions={len(captions)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
