#!/usr/bin/env python3
"""Deterministic audio metadata and beat-window verification for Mr Popular."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import numpy as np

SOURCE_START = 45.720090
SOURCE_END = 77.299090
WINDOW_DUR = SOURCE_END - SOURCE_START  # 31.579s
FPS = 30
FRAMES = 948

MARKERS = [
    ("hook", 0, 45.720),
    ("setup_1", 82, 48.448),
    ("setup_2", 164, 51.177),
    ("setup_3", 245, 53.894),
    ("setup_4", 327, 56.633),
    ("backspin_1_start", 400, 59.053),
    ("impact_1", 429, 60.035),
    ("echo", 491, 62.079),
    ("scope_wipe", 573, 64.807),
    ("dominant_impact", 654, 67.535),
    ("mechanism_match", 736, 70.264),
    ("stutter", 818, 72.992),
    ("texture_hold", 859, 74.350),
    ("backspin_2_start", 900, 75.720),
    ("terminal_impact", 920, 76.394),
    ("loop_end", 947, 77.299),
]


def probe_duration(path: pathlib.Path) -> tuple[float, int, int]:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    data = json.loads(out)
    audio = [s for s in data["streams"] if s["codec_type"] == "audio"][0]
    return float(data["format"]["duration"]), int(audio["sample_rate"]), int(audio["channels"])


def compute_rms_profile(path: pathlib.Path, start: float, duration: float) -> dict[str, float]:
    sr = 22050
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            f"{start:.6f}",
            "-t",
            f"{duration:.6f}",
            "-i",
            str(path),
            "-ac",
            "1",
            "-ar",
            str(sr),
            "-f",
            "f32le",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    samples = np.frombuffer(raw, dtype=np.float32)
    energies: dict[str, float] = {}
    for name, frame, _src_t in MARKERS:
        t = min(duration - 0.05, max(0.0, frame / FPS))
        idx = int(t * sr)
        seg = samples[max(0, idx - 220) : min(len(samples), idx + 1100)]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        energies[name] = round(rms, 4)
    return energies


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: python demo/scripts/analyze_beats.py <path-to-mp3>", file=sys.stderr)
        return 2
    mp3 = pathlib.Path(sys.argv[1])
    if not mp3.exists():
        print(f"ERROR: file not found: {mp3}", file=sys.stderr)
        return 1

    dur, sr, ch = probe_duration(mp3)
    energies = compute_rms_profile(mp3, SOURCE_START, WINDOW_DUR)

    report = {
        "file_name": mp3.name,
        "duration_s": round(dur, 6),
        "sample_rate": sr,
        "channels": ch,
        "source_window": {"start_s": SOURCE_START, "end_s": SOURCE_END, "length_s": round(WINDOW_DUR, 6)},
        "composition": {"fps": FPS, "duration_in_frames": FRAMES, "encoded_duration_s": round(FRAMES / FPS, 3)},
        "markers": [
            {
                "name": name,
                "frame": frame,
                "reel_time_s": round(frame / FPS, 3),
                "source_time_s": src_t,
                "rms_energy": energies[name],
            }
            for name, frame, src_t in MARKERS
        ],
    }

    out_path = pathlib.Path(__file__).resolve().parent.parent / "out" / "beat_analysis.json"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    print(f"analyze_beats: OK ({mp3.name}, dur={dur:.3f}s, {sr}Hz {ch}ch)")
    print(f"  window: {SOURCE_START:.6f}..{SOURCE_END:.6f} ({WINDOW_DUR:.3f}s, {FRAMES}f @ {FPS}fps)")
    print(f"  dominant_impact (f654) rms={energies['dominant_impact']}, impact_1 (f429) rms={energies['impact_1']}, terminal (f920) rms={energies['terminal_impact']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
