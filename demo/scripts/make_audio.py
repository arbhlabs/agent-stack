#!/usr/bin/env python3
"""Build three audio masters for Agent Stack reel v2:
1. mix_mr_popular.wav  -> exact 45.720090-77.299090 extract + phrase-ducked VO (local preview ONLY)
2. mix_public.wav      -> original procedural bed synced to f429/f654/f920 + VO (GitHub master)
3. mix_voice_only.wav  -> clean VO + subtle UI ticks, NO Mr Popular track (Instagram upload master)
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess
import sys
import wave

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
TIMELINE = ROOT / "remotion" / "src" / "timeline.json"
SR = 48000
SOURCE_START = 45.720090
WINDOW_LEN = 31.579000
TOTAL_S = 31.600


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


def loudnorm_two_pass(pre_wav: pathlib.Path, out_wav: pathlib.Path, target_i: float = -14.0, target_tp: float = -2.2) -> str:
    p1 = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-v",
            "info",
            "-i",
            str(pre_wav),
            "-af",
            f"loudnorm=I={target_i}:TP={target_tp}:LRA=9:print_format=json",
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
        raise RuntimeError(f"loudnorm pass 1 failed on {pre_wav}")
    stats = json.loads(m.group(0))
    af = (
        f"loudnorm=I={target_i}:TP={target_tp}:LRA=9:"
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
            str(pre_wav),
            "-af",
            af,
            "-ar",
            str(SR),
            "-ac",
            "2",
            str(out_wav),
        ],
        check=True,
    )
    return f"{stats['input_i']} -> {target_i} LUFS (TP<={target_tp})"


def build_phrase_duck(vo: np.ndarray, beats: list[dict[str, object]], n: int, floor: float = 0.22, ceil: float = 0.52) -> np.ndarray:
    """Phrase-level ducking (never syllable pumping) keeping VO 10-18 LU above music."""
    duck = np.full(n, ceil, dtype=np.float64)
    ramp = int(0.18 * SR)
    for b in beats:
        s = max(0, int(round(float(b["start"]) * SR)))
        e = min(n, int(round(float(b["end"]) * SR)))
        duck[s:e] = floor
        r0 = max(0, s - ramp)
        if s > r0:
            duck[r0:s] = np.minimum(duck[r0:s], np.linspace(ceil, floor, s - r0))
        r1 = min(n, e + ramp)
        if r1 > e:
            duck[e:r1] = np.minimum(duck[e:r1], np.linspace(floor, ceil, r1 - e))
    return duck


def build_procedural_bed(n: int, markers: dict[str, int], fps: int) -> np.ndarray:
    """Original synthesized bed aligned cleanly to f429, f654, f920."""
    t = np.arange(n, dtype=np.float64) / SR
    bed = np.zeros(n, dtype=np.float64)

    # Warm dark harmonic drone
    for idx, f in enumerate((55.0, 110.0, 164.81, 220.0)):
        bed += (0.04 / (idx * 0.5 + 1.0)) * np.sin(2 * np.pi * f * t + idx * 0.2)

    # 88 BPM quarter-note pulse matching reel tempo grid
    beat_s = 60.0 / 88.0
    for k in range(int(TOTAL_S / beat_s) + 1):
        bt = k * beat_s
        # Drop out briefly before f429 and f920 for anticipation
        if 13.70 <= bt < 14.28 or 30.00 <= bt < 30.65:
            continue
        s = int(bt * SR)
        seg = min(int(0.24 * SR), n - s)
        if seg <= 0:
            continue
        lt = np.arange(seg, dtype=np.float64) / SR
        kf = 100.0 * np.exp(-lt * 20.0) + 42.0
        bed[s : s + seg] += 0.14 * np.sin(2 * np.pi * np.cumsum(kf) / SR) * np.exp(-lt * 11.0)
        if k % 2 == 1:
            nf = [261.63, 329.63, 392.0, 440.0][k % 4]
            bed[s : s + seg] += 0.032 * np.sin(2 * np.pi * nf * lt) * np.exp(-lt * 17.0)

    # Measured impacts at f429 (proof), f654 (dominant), f920 (terminal)
    for key, amp, freq in (("impact_1", 0.22, 165.0), ("dominant_impact", 0.30, 110.0), ("terminal_impact", 0.24, 146.83)):
        s = int((markers[key] / fps) * SR)
        seg = min(int(0.95 * SR), n - s)
        if seg > 0:
            lt = np.arange(seg, dtype=np.float64) / SR
            hit = amp * (np.sin(2 * np.pi * freq * lt) + 0.45 * np.sin(2 * np.pi * freq * 2.0 * lt)) * np.exp(-lt * 4.2)
            bed[s : s + seg] += hit

    # Clean loop-friendly fades (10 ms in, 60 ms out)
    fi = int(0.015 * SR)
    fo = int(0.08 * SR)
    bed[:fi] *= np.linspace(0.0, 1.0, fi)
    bed[-fo:] *= np.linspace(1.0, 0.0, fo)
    return bed


def build_subtle_ui_ticks(n: int, markers: dict[str, int], fps: int) -> np.ndarray:
    """Subtle non-musical click/whoosh cues for voice-only Instagram master."""
    fx = np.zeros(n, dtype=np.float64)
    for key in ("setup_1", "setup_2", "setup_3", "setup_4", "impact_1", "dominant_impact", "terminal_impact"):
        s = int((markers[key] / fps) * SR)
        seg = min(int(0.06 * SR), n - s)
        if seg > 0:
            lt = np.arange(seg, dtype=np.float64) / SR
            fx[s : s + seg] += 0.055 * np.sin(2 * np.pi * 620.0 * lt) * np.exp(-lt * 65.0)
    return fx


def main() -> int:
    mp3_path = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else None
    tl = json.loads(TIMELINE.read_text(encoding="utf-8"))
    n = int(round(TOTAL_S * SR))
    vo_raw = read_wav_mono(OUT / "vo.wav")
    vo = np.zeros(n, dtype=np.float64)
    vo[: min(len(vo_raw), n)] = vo_raw[: min(len(vo_raw), n)]

    duck = build_phrase_duck(vo, tl["beats"], n, floor=0.22, ceil=0.56)

    # 1. Voice-only Instagram master
    fx = build_subtle_ui_ticks(n, tl["markers"], tl["fps"])
    pre_vo = OUT / "mix_pre_voice_only.wav"
    out_vo = OUT / "mix_final_voice_only.wav"
    write_wav_mono(pre_vo, vo * 0.96 + fx)
    r_vo = loudnorm_two_pass(pre_vo, out_vo)
    print(f"  voice_only: {r_vo}")

    # 2. Public original procedural bed master
    bed = build_procedural_bed(n, tl["markers"], tl["fps"])
    pre_pub = OUT / "mix_pre_public.wav"
    out_pub = OUT / "mix_final_public.wav"
    write_wav_mono(pre_pub, vo * 0.96 + bed * duck * 0.65)
    r_pub = loudnorm_two_pass(pre_pub, out_pub)
    print(f"  public:     {r_pub}")

    # 3. Local-only Mr Popular preview master (exact 45.720090-77.299090 extract, NO reverse/retime/pitch)
    if mp3_path and mp3_path.exists():
        ext_wav = OUT / "mr_popular_extract.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-v",
                "error",
                "-ss",
                f"{SOURCE_START:.6f}",
                "-t",
                f"{WINDOW_LEN:.6f}",
                "-i",
                str(mp3_path),
                "-ar",
                str(SR),
                "-ac",
                "1",
                str(ext_wav),
            ],
            check=True,
        )
        song_raw = read_wav_mono(ext_wav)
        song = np.zeros(n, dtype=np.float64)
        song[: min(len(song_raw), n)] = song_raw[: min(len(song_raw), n)]
        # Tiny 12ms micro-fade on extract edges only to prevent DC click
        fi, fo = int(0.012 * SR), int(0.03 * SR)
        song[:fi] *= np.linspace(0.0, 1.0, fi)
        song[-fo:] *= np.linspace(1.0, 0.0, fo)

        pre_mp = OUT / "mix_pre_mr_popular.wav"
        out_mp = OUT / "mix_final_mr_popular.wav"
        write_wav_mono(pre_mp, vo * 0.98 + song * duck * 0.42)
        r_mp = loudnorm_two_pass(pre_mp, out_mp)
        print(f"  mr_popular: {r_mp} (LOCAL PREVIEW ONLY)")
    else:
        print("  mr_popular: skipped (no external MP3 path supplied)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
