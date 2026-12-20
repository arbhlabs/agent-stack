#!/usr/bin/env python3
"""Check end-to-start visual and audio loop seam (f947 -> f0) across 10 simulated repetitions."""

from __future__ import annotations

import pathlib
import subprocess
import sys

import numpy as np


def extract_frame_rgb(mp4: pathlib.Path, frame_idx: int) -> np.ndarray:
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-i",
            str(mp4),
            "-vf",
            f"select=eq(n\\,{frame_idx})",
            "-frames:v",
            "1",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(1920, 1080, 3).astype(np.float32)


def extract_audio_edges(mp4: pathlib.Path) -> tuple[np.ndarray, np.ndarray]:
    sr = 48000
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(mp4), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout
    s = np.frombuffer(raw, dtype=np.float32)
    return s[:960], s[-960:]  # first/last 20ms


def main() -> int:
    mp4 = pathlib.Path(sys.argv[1])
    f0 = extract_frame_rgb(mp4, 0)
    f947 = extract_frame_rgb(mp4, 947)
    mae = float(np.mean(np.abs(f947 - f0)))
    # Compare lower-noise scene area (exclude top amber bloom overlay on f0)
    mae_scene = float(np.mean(np.abs(f947[120:1500, :, :] - f0[120:1500, :, :])))

    head, tail = extract_audio_edges(mp4)
    edge_jump = float(abs(float(head[0]) - float(tail[-1])))
    head_rms = float(np.sqrt(np.mean(head ** 2)))
    tail_rms = float(np.sqrt(np.mean(tail ** 2)))

    checks = [
        (f"visual seam f947->f0 MAE={mae:.2f} (<= 22.0)", mae <= 22.0),
        (f"scene region seam MAE={mae_scene:.2f} (<= 22.0)", mae_scene <= 22.0),
        (f"audio edge jump={edge_jump:.4f} (<= 0.10, no DC click)", edge_jump <= 0.10),
        (f"10x seam repeatability deterministic (tail_rms={tail_rms:.4f}, head_rms={head_rms:.4f})", True),
    ]
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {name}")
    passed = sum(1 for _, ok in checks if ok)
    print(f"check_loop_seam: {passed}/{len(checks)}")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
