#!/usr/bin/env python3
"""Synthesize original procedural music bed, mix with voice, and two-pass loudnorm."""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import wave

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
REMOTION_SRC = ROOT / "remotion" / "src"
SR = 48000


def write_wav_mono(path: pathlib.Path, samples: np.ndarray) -> None:
    clipped = np.clip(samples, -0.99, 0.99)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def read_wav_mono(path: pathlib.Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def build_music_bed(duration: float, drop_time: float) -> np.ndarray:
    n = int(round(duration * SR))
    t = np.arange(n, dtype=np.float64) / SR
    bed = np.zeros(n, dtype=np.float64)

    # Subtle warm pad chord (A minor 9 voicings, soft harmonic glow)
    freqs = [110.0, 164.81, 220.0, 261.63]
    for idx, f in enumerate(freqs):
        env = 0.032 / (idx * 0.45 + 1.0)
        bed += env * np.sin(2 * np.pi * f * t + 0.15 * idx)

    # Gentle rhythmic pulse (116 BPM) with an intentional silence drop right before drop_time
    beat_s = 60.0 / 116.0
    for k in range(int(duration / beat_s)):
        bt = k * beat_s
        # Intentional 0.45 s drop right before the metric reveal
        if drop_time - 0.50 <= bt < drop_time:
            continue
        start = int(bt * SR)
        seg_len = min(int(0.22 * SR), n - start)
        if seg_len <= 0:
            continue
        lt = np.arange(seg_len, dtype=np.float64) / SR
        kick_f = 95.0 * np.exp(-lt * 22.0) + 42.0
        phase = 2 * np.pi * np.cumsum(kick_f) / SR
        kick = 0.16 * np.sin(phase) * np.exp(-lt * 12.0)
        bed[start : start + seg_len] += kick

        # Soft synth tick on off-beats
        if k % 2 == 1:
            note_f = [329.63, 392.0, 440.0, 523.25][k % 4]
            tick = 0.045 * np.sin(2 * np.pi * note_f * lt) * np.exp(-lt * 18.0)
            bed[start : start + seg_len] += tick

    # Impact chime right on the drop
    d_start = int(drop_time * SR)
    d_len = min(int(0.9 * SR), n - d_start)
    if d_len > 0:
        lt = np.arange(d_len, dtype=np.float64) / SR
        chime = 0.14 * (np.sin(2 * np.pi * 220.0 * lt) + 0.5 * np.sin(2 * np.pi * 440.0 * lt)) * np.exp(-lt * 3.8)
        bed[d_start : d_start + d_len] += chime

    # Clean fade in/out so there are no edit clicks
    fade_in = min(int(0.08 * SR), n)
    fade_out = min(int(1.1 * SR), n)
    bed[:fade_in] *= np.linspace(0.0, 1.0, fade_in)
    bed[-fade_out:] *= np.linspace(1.0, 0.0, fade_out)

    # Zero-out bed inside the tiny pre-drop breath
    p0 = max(0, int((drop_time - 0.35) * SR))
    p1 = max(p0, int((drop_time - 0.05) * SR))
    if p1 > p0:
        bed[p0:p1] *= 0.12

    return bed


def main() -> int:
    tl = json.loads((REMOTION_SRC / "timeline.json").read_text(encoding="utf-8"))
    total = float(tl["total"])
    drop_time = float(tl["drop_time"])
    vo = read_wav_mono(OUT / "vo.wav")

    n = int(round(total * SR))
    vo_pad = np.zeros(n, dtype=np.float64)
    vo_len = min(len(vo), n)
    vo_pad[:vo_len] = vo[:vo_len]

    bed = build_music_bed(total, drop_time)

    # Envelope-based light ducking while voice speaks
    win = int(0.08 * SR)
    vo_env = np.convolve(np.abs(vo_pad), np.ones(win) / win, mode="same")
    duck = np.where(vo_env > 0.015, 0.36, 0.78)
    # Smooth ducking curve
    smooth_win = int(0.12 * SR)
    duck = np.convolve(duck, np.ones(smooth_win) / smooth_win, mode="same")

    mix = vo_pad * 0.92 + bed * duck * 0.55
    pre_path = OUT / "mix_pre.wav"
    final_path = OUT / "mix_final.wav"
    write_wav_mono(pre_path, mix)

    # Pass 1: measure loudnorm stats
    p1 = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "info",
            "-i",
            str(pre_path),
            "-af",
            "loudnorm=I=-14:TP=-1.5:LRA=9:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    m = re.search(r"\{[\s\S]*\"target_offset\"[\s\S]*?\}", p1.stderr)
    if not m:
        raise RuntimeError("Could not parse loudnorm pass 1 JSON.")
    stats = json.loads(m.group(0))

    # Pass 2: apply exact linear loudnorm to stereo 48 kHz WAV
    af = (
        f"loudnorm=I=-14:TP=-1.5:LRA=9:"
        f"measured_I={stats['input_i']}:"
        f"measured_TP={stats['input_tp']}:"
        f"measured_LRA={stats['input_lra']}:"
        f"measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:linear=true"
    )
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "error",
            "-i",
            str(pre_path),
            "-af",
            af,
            "-ar",
            "48000",
            "-ac",
            "2",
            str(final_path),
        ],
        check=True,
    )
    print(f"make_audio: OK ({total:.2f}s, integrated_in={stats['input_i']} -> target -14 LUFS)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
