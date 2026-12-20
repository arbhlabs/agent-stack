#!/usr/bin/env python3
"""Render contact sheet (0.5s intervals), 16 marker stills, and clean cover poster."""

from __future__ import annotations

import math
import pathlib
import subprocess
import sys

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
ASSETS = ROOT.parent / "docs" / "assets"
MARKER_FRAMES = [0, 82, 164, 245, 327, 400, 429, 491, 573, 654, 736, 818, 859, 900, 920, 947]


def main() -> int:
    mp4 = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "agent_stack_reel_public.mp4"
    frames_dir = OUT / "sheet_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old in frames_dir.glob("*.png"):
        old.unlink()

    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", str(mp4), "-vf", "fps=2,scale=270:480", str(frames_dir / "f_%03d.png")],
        check=True,
    )
    files = sorted(frames_dir.glob("f_*.png"))
    cols = 8
    rows = math.ceil(len(files) / cols)
    tw, th, pad = 270, 480, 8
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad) + pad), (15, 20, 28))
    draw = ImageDraw.Draw(sheet)
    for idx, fp in enumerate(files):
        img = Image.open(fp)
        r, c = divmod(idx, cols)
        x, y = pad + c * (tw + pad), pad + r * (th + pad)
        sheet.paste(img, (x, y))
        draw.rectangle([x + 6, y + 6, x + 88, y + 30], fill=(11, 15, 20))
        draw.text((x + 12, y + 11), f"{idx * 0.5:4.1f}s", fill=(251, 191, 36))
    sheet_path = OUT / "contact_sheet_v2.png"
    sheet.save(sheet_path)

    # Extract all 16 full-res marker stills
    stills_dir = OUT / "stills"
    stills_dir.mkdir(parents=True, exist_ok=True)
    for old in stills_dir.glob("*.png"):
        old.unlink()
    for fr in MARKER_FRAMES:
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-i",
                str(mp4),
                "-vf",
                f"select=eq(n\\,{fr})",
                "-frames:v",
                "1",
                str(stills_dir / f"f{fr:03d}.png"),
            ],
            check=True,
        )

    # Save clean cover poster from f429 (first payoff proof)
    poster_v2 = OUT / "poster_v2.png"
    poster_v2.write_bytes((stills_dir / "f429.png").read_bytes())
    ASSETS.mkdir(parents=True, exist_ok=True)
    (ASSETS / "poster.png").write_bytes(poster_v2.read_bytes())

    print(f"contact_sheet_v2: OK ({len(files)} frames)")
    print(f"marker_stills: OK ({len(MARKER_FRAMES)} full-res frames in {stills_dir})")
    print(f"poster_v2: OK ({poster_v2})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
