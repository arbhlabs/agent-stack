#!/usr/bin/env python3
"""Render captions and scenes layers separately and verify zero overlap and IG UI safe zones."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import numpy as np
from scipy.ndimage import binary_dilation, label

ROOT = pathlib.Path(__file__).resolve().parent.parent
REMOTION = ROOT / "remotion"
LAYERS = ROOT / "out" / "layers"
W, H, S = 270, 480, 4


def render_layer(layer: str, skip_render: bool) -> np.ndarray:
    LAYERS.mkdir(parents=True, exist_ok=True)
    out_mp4 = LAYERS / f"{layer}.mp4"
    if not skip_render:
        cli = REMOTION / "node_modules" / "@remotion" / "cli" / "remotion-cli.js"
        build_dir = REMOTION / "build"
        props = json.dumps({"layer": layer})
        subprocess.run(
            [
                "node",
                str(cli),
                "render",
                str(build_dir),
                "Reel",
                str(out_mp4),
                "--scale=0.25",
                "--concurrency=2",
                "--crf=12",
                "--log=error",
                f"--props={props}",
            ],
            cwd=str(REMOTION),
            check=True,
        )
    raw = subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-threads",
            "2",
            "-i",
            str(out_mp4),
            "-vf",
            "fps=5",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "gray",
            "-",
        ],
        capture_output=True,
        check=True,
    ).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W)


def build_mask(frame: np.ndarray, thr: int = 40) -> np.ndarray:
    m = frame > thr
    lab, n = label(m)
    if n == 0:
        return m
    sizes = np.bincount(lab.ravel())
    keep = sizes >= 4
    keep[0] = False
    return keep[lab]


def ui_zone_pixels(mask: np.ndarray) -> int:
    bottom = int(mask[1536 // S :, :].sum())
    right = int(mask[1000 // S :, 918 // S :].sum())
    return bottom + right


def main() -> int:
    skip = "--skip-render" in sys.argv
    cap = render_layer("captions", skip)
    sc = render_layer("scenes", skip)
    n = min(len(cap), len(sc))
    st = np.ones((5, 5), dtype=bool)
    bad: list[tuple[float, int, int, int]] = []
    for i in range(n):
        t = i / 5.0
        cm = build_mask(cap[i], 40)
        cm_dil = binary_dilation(cm, st)
        sm = build_mask(sc[i], 40)
        ov = int((cm_dil & sm).sum())
        ui = ui_zone_pixels(sm) + ui_zone_pixels(cm)
        if ov > 2 or ui > 2:
            ys, _ = np.nonzero(cm_dil & sm) if ov > 2 else np.nonzero(sm | cm)
            first_y = int(ys.min() * S) if len(ys) else -1
            bad.append((round(t, 1), ov, ui, first_y))
    for item in bad:
        print("t=%5.1f overlap_px=%d ui_px=%d first_y=%d" % item)
    print(f"overlap check: {n} frames, {len(bad)} bad")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
