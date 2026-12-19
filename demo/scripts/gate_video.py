#!/usr/bin/env python3
"""Deterministic video/audio ship gate for the final launch reel MP4."""

from __future__ import annotations

import hashlib
import json
import pathlib
import re
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
TIMELINE = ROOT / "remotion" / "src" / "timeline.json"


def probe(path: pathlib.Path) -> dict:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return json.loads(out)


def main() -> int:
    tl = json.loads(TIMELINE.read_text(encoding="utf-8"))
    expected_total = float(tl["total"])
    targets = [pathlib.Path(a) for a in sys.argv[1:]] or [ROOT / "out" / "agent_stack_launch.mp4"]
    checks: list[tuple[str, bool]] = []

    for mp4 in targets:
        d = probe(mp4)
        v = [s for s in d["streams"] if s["codec_type"] == "video"][0]
        a = [s for s in d["streams"] if s["codec_type"] == "audio"][0]

        checks.append((f"{mp4.name} 1080x1920", (v["width"], v["height"]) == (1080, 1920)))
        checks.append((f"{mp4.name} 30fps", v.get("r_frame_rate") == "30/1"))
        checks.append(
            (
                f"{mp4.name} h264 yuv420p",
                v.get("codec_name") == "h264" and v.get("pix_fmt") == "yuv420p",
            )
        )
        checks.append(
            (
                f"{mp4.name} aac 48k",
                a.get("codec_name") == "aac" and a.get("sample_rate") == "48000",
            )
        )
        head = mp4.read_bytes()[:4096]
        checks.append((f"{mp4.name} faststart", b"moov" in head))
        dur = float(d["format"]["duration"])
        checks.append((f"{mp4.name} duration {dur:.2f}s ~ {expected_total:.2f}s", abs(dur - expected_total) < 0.2))
        checks.append((f"{mp4.name} duration in 25..35s", 25.0 <= dur <= 35.0))

        ebur = subprocess.run(
            ["ffmpeg", "-v", "info", "-i", str(mp4), "-af", "ebur128=peak=true", "-f", "null", "-"],
            capture_output=True,
            text=True,
            check=True,
        ).stderr
        loud_i = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", ebur)[-1])
        peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", ebur)[-1])
        checks.append((f"{mp4.name} loudness {loud_i:.1f} LUFS (-15..-13)", -15.0 <= loud_i <= -13.0))
        checks.append((f"{mp4.name} true peak {peak:.1f} dBTP (<= -1.0)", peak <= -1.0))

        sha = hashlib.sha256(mp4.read_bytes()).hexdigest()
        print(f"SHA256 {mp4.name}: {sha}")

    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    passed = sum(1 for _, ok in checks if ok)
    print(f"gate {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
