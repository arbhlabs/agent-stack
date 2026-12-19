#!/usr/bin/env python3
"""Render a contact sheet covering every 0.5 seconds of the final MP4, plus poster PNG."""

from __future__ import annotations

import math
import pathlib
import subprocess
import sys

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
ASSETS = ROOT.parent / "docs" / "assets"


def main() -> int:
    mp4 = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else OUT / "agent_stack_launch.mp4"
    frames_dir = OUT / "sheet_frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old in frames_dir.glob("*.png"):
        old.unlink()

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(mp4),
            "-vf",
            "fps=2,scale=270:480",
            str(frames_dir / "f_%03d.png"),
        ],
        check=True,
    )
    files = sorted(frames_dir.glob("f_*.png"))
    if not files:
        raise RuntimeError("No frames extracted for contact sheet.")

    cols = 8
    rows = math.ceil(len(files) / cols)
    tw, th = 270, 480
    pad = 8
    sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad) + pad), (15, 20, 28))
    draw = ImageDraw.Draw(sheet)

    for idx, fp in enumerate(files):
        img = Image.open(fp)
        r = idx // cols
        c = idx % cols
        x = pad + c * (tw + pad)
        y = pad + r * (th + pad)
        sheet.paste(img, (x, y))
        draw.rectangle([x + 6, y + 6, x + 88, y + 30], fill=(11, 15, 20))
        draw.text((x + 12, y + 11), f"{idx * 0.5:4.1f}s", fill=(251, 191, 36))

    sheet_path = OUT / "contact_sheet.png"
    sheet.save(sheet_path)

    # Save full-res poster frame (at ~11.8s: the real Antigravity token metric card!)
    ASSETS.mkdir(parents=True, exist_ok=True)
    poster_out = OUT / "poster.png"
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-ss",
            "11.8",
            "-i",
            str(mp4),
            "-frames:v",
            "1",
            str(poster_out),
        ],
        check=True,
    )
    poster_docs = ASSETS / "poster.png"
    poster_docs.write_bytes(poster_out.read_bytes())

    print(f"contact_sheet: OK ({len(files)} frames -> {sheet_path})")
    print(f"poster: OK ({poster_out} + {poster_docs})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
