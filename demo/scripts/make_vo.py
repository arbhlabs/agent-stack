#!/usr/bin/env python3
"""Generate paced v2 voiceover segments aligned to the 31.579s Mr Popular arc.

Uses local neural TTS (en-US-BrianNeural, calm natural pace) with explicit
inter-phrase timing aligned to the locked beat map, plus exact word timings.
"""

from __future__ import annotations

import asyncio
import json
import pathlib
import subprocess
import wave

import edge_tts
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
OUT.mkdir(parents=True, exist_ok=True)
SR = 48000
TOTAL_S = 31.600  # 948 frames @ 30fps

VOICE = "en-US-BrianNeural"
RATE = "-2%"

# Locked semantic beats: (id, start_s, max_end_s, spoken_text)
BEATS = [
    ("hook", 0.00, 3.30, "Why did the same Antigravity request use ten thousand nine hundred seven fewer tokens?"),
    ("problem", 3.45, 6.65, "Four AI tools were reloading the same instructions."),
    ("partial_payoff", 6.80, 10.80, "One installer gave them a shared brain. But that is not the token answer."),
    ("reopen", 11.00, 14.20, "What changed was not the task. It was what reached the model."),
    ("proof", 14.40, 21.60, "In one Windows smoke test, the same request went from thirty-one thousand two hundred two to twenty thousand two hundred ninety-five. Twelve unrelated plugins were disabled."),
    ("mechanism", 21.95, 25.80, "Only matched skills load. Compact rules point deeper. Checkpoints restore once."),
    ("doctor", 26.00, 29.15, "It checks itself and restores your originals."),
    ("cta", 29.30, 31.30, "Agent Stack. Your workflow follows."),
]

FULL_SCRIPT = " ".join(b[3] for b in BEATS)


def read_wav_mono(path: pathlib.Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def write_wav_mono(path: pathlib.Path, samples: np.ndarray) -> None:
    clipped = np.clip(samples, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


async def synth_beat(beat_id: str, text: str, seg_dir: pathlib.Path) -> tuple[np.ndarray, list[dict[str, object]], float]:
    mp3 = seg_dir / f"{beat_id}.mp3"
    wav = seg_dir / f"{beat_id}.wav"
    comm = edge_tts.Communicate(text, VOICE, rate=RATE, boundary="WordBoundary")
    words: list[dict[str, object]] = []
    with mp3.open("wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                st = chunk["offset"] / 10_000_000.0
                du = chunk["duration"] / 10_000_000.0
                words.append({"word": chunk["text"], "start": st, "end": st + du})

    trim = max(0.0, float(words[0]["start"]) - 0.015) if words else 0.0
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-ss",
            f"{trim:.3f}",
            "-i",
            str(mp3),
            "-ar",
            str(SR),
            "-ac",
            "1",
            str(wav),
        ],
        check=True,
    )
    samples = read_wav_mono(wav)
    # Trim trailing silence below -42 dB while keeping 60 ms natural tail
    abs_s = np.abs(samples)
    active = np.nonzero(abs_s > 0.008)[0]
    if len(active):
        end_idx = min(len(samples), int(active[-1]) + int(0.06 * SR))
        samples = samples[:end_idx]
    shifted = [
        {
            "word": str(w["word"]),
            "start": round(max(0.0, float(w["start"]) - trim), 3),
            "end": round(max(0.01, float(w["end"]) - trim), 3),
            "beat": beat_id,
        }
        for w in words
    ]
    dur = len(samples) / SR
    return samples, shifted, dur


async def main() -> None:
    seg_dir = OUT / "vo_segments"
    seg_dir.mkdir(parents=True, exist_ok=True)

    master = np.zeros(int(round(TOTAL_S * SR)), dtype=np.float64)
    all_words: list[dict[str, object]] = []
    beat_report: list[dict[str, object]] = []
    cursor_s = 0.0

    for beat_id, target_start, max_end, text in BEATS:
        samples, words, raw_dur = await synth_beat(beat_id, text, seg_dir)
        actual_start = max(target_start, cursor_s)
        slot_avail = max(0.6, max_end - actual_start)
        if raw_dur > slot_avail:
            # Gentle tempo fit (never pitch-shift) only when a line slightly overflows its beat window
            ratio = min(1.22, raw_dur / slot_avail)
            fit_in = seg_dir / f"{beat_id}_fit_in.wav"
            fit_out = seg_dir / f"{beat_id}_fit_out.wav"
            write_wav_mono(fit_in, samples)
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-v",
                    "error",
                    "-i",
                    str(fit_in),
                    "-af",
                    f"atempo={ratio:.4f}",
                    "-ar",
                    str(SR),
                    "-ac",
                    "1",
                    str(fit_out),
                ],
                check=True,
            )
            samples = read_wav_mono(fit_out)
            dur = len(samples) / SR
            words = [
                {
                    "word": w["word"],
                    "start": round(float(w["start"]) / ratio, 3),
                    "end": round(float(w["end"]) / ratio, 3),
                    "beat": beat_id,
                }
                for w in words
            ]
        else:
            dur = raw_dur

        s_idx = int(round(actual_start * SR))
        e_idx = min(len(master), s_idx + len(samples))
        master[s_idx:e_idx] += samples[: e_idx - s_idx]

        for w in words:
            all_words.append(
                {
                    "word": w["word"],
                    "start": round(actual_start + float(w["start"]), 3),
                    "end": round(actual_start + float(w["end"]), 3),
                    "beat": beat_id,
                }
            )
        beat_report.append(
            {
                "beat": beat_id,
                "start": round(actual_start, 3),
                "end": round(actual_start + dur, 3),
                "duration": round(dur, 3),
                "text": text,
            }
        )
        cursor_s = actual_start + dur + 0.14
        print(f"  [{beat_id:14s}] {actual_start:5.2f} -> {actual_start + dur:5.2f} ({dur:4.2f}s) | {len(words)}w")

    vo_path = OUT / "vo.wav"
    write_wav_mono(vo_path, master)

    timings = {
        "voice": VOICE,
        "provider": "edge-tts (local neural fallback; ElevenLabs unavailable without credentials)",
        "rate": RATE,
        "script": FULL_SCRIPT,
        "vo_duration": round(cursor_s - 0.14, 3),
        "total_duration": TOTAL_S,
        "beats": beat_report,
        "words": all_words,
    }
    (OUT / "word_timings.json").write_text(json.dumps(timings, indent=2) + "\n", encoding="utf-8")
    print(f"make_vo v2: OK ({len(all_words)} words, span=0.00..{timings['vo_duration']:.2f}s)")


if __name__ == "__main__":
    asyncio.run(main())
