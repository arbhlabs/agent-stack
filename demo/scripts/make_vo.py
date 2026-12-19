#!/usr/bin/env python3
"""Generate voiceover + exact word timings locally via edge-tts."""

from __future__ import annotations

import asyncio
import json
import pathlib
import subprocess

import edge_tts

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
OUT.mkdir(parents=True, exist_ok=True)

SCRIPT = (
    "Every AI tool made me rebuild the same brain. So I packaged it. "
    "One installer gives Claude, Codex, Copilot, and Antigravity the same skills, "
    "notes, checkpoints, and guardrails. "
    "One real Antigravity smoke test dropped by 10,907 tokens. "
    "It installs, checks itself, and rolls back cleanly. "
    "Download Agent Stack. Your workflow follows."
)

VOICE = "en-US-AndrewNeural"


async def synthesize() -> None:
    mp3_path = OUT / "vo_raw.mp3"
    timings_path = OUT / "word_timings.json"
    wav_path = OUT / "vo.wav"

    communicate = edge_tts.Communicate(SCRIPT, VOICE, rate="+4%", boundary="WordBoundary")
    words: list[dict[str, object]] = []
    with mp3_path.open("wb") as audio_file:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                audio_file.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 10_000_000.0
                dur = chunk["duration"] / 10_000_000.0
                words.append(
                    {
                        "word": chunk["text"],
                        "start": round(start, 3),
                        "end": round(start + dur, 3),
                    }
                )

    if not words:
        raise RuntimeError("No word boundaries returned by edge-tts.")

    # Trim leading silence so voice begins right at t=0.00s.
    first_start = float(words[0]["start"])
    trim = max(0.0, first_start - 0.02)
    shifted = [
        {
            "word": w["word"],
            "start": round(max(0.0, float(w["start"]) - trim), 3),
            "end": round(max(0.01, float(w["end"]) - trim), 3),
        }
        for w in words
    ]

    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-ss",
            f"{trim:.3f}",
            "-i",
            str(mp3_path),
            "-ar",
            "48000",
            "-ac",
            "1",
            str(wav_path),
        ],
        check=True,
    )

    probe = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(wav_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    vo_duration = round(float(probe.stdout.strip()), 3)

    timings_path.write_text(
        json.dumps(
            {
                "voice": VOICE,
                "script": SCRIPT,
                "trimmed_leading_s": round(trim, 3),
                "vo_duration": vo_duration,
                "words": shifted,
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"make_vo: OK ({len(shifted)} words, vo_duration={vo_duration:.2f}s, trim={trim:.3f}s)")


if __name__ == "__main__":
    asyncio.run(synthesize())
