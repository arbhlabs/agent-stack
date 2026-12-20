#!/usr/bin/env python3
"""Run local ASR (faster-whisper) on the final MP4 and verify the 4 core listener facts."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import numpy as np
from faster_whisper import WhisperModel

REQUIRED_FACTS = [
    ("before_value_31202", ("31,202", "31202", "thirty-one thousand")),
    ("after_value_20295", ("20,295", "20295", "twenty thousand")),
    ("plugins_disabled_12", ("12", "twelve")),
    ("mechanisms", ("matched", "skills", "compact", "checkpoints")),
    ("cta_agent_stack", ("agent stack", "workflow")),
]


def main() -> int:
    mp4 = pathlib.Path(sys.argv[1])
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(mp4), "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
        capture_output=True,
        check=True,
    ).stdout
    audio = np.frombuffer(raw, dtype=np.float32)
    model = WhisperModel("tiny.en", device="cpu", compute_type="int8")
    segments, _info = model.transcribe(audio, beam_size=1, vad_filter=False)
    transcript = " ".join(seg.text.strip() for seg in segments).strip()
    low = transcript.lower()

    results = []
    for name, keys in REQUIRED_FACTS:
        ok = any(k in low for k in keys)
        results.append((name, ok))

    out_path = pathlib.Path(__file__).resolve().parent.parent / "out" / "listener_packet.json"
    out_path.write_text(
        json.dumps(
            {
                "file": mp4.name,
                "asr_model": "faster-whisper tiny.en",
                "transcript": transcript,
                "checks": {name: ok for name, ok in results},
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )

    print(f"ASR transcript: {transcript}")
    for name, ok in results:
        print(f"{'PASS' if ok else 'FAIL'} fact:{name}")
    passed = sum(1 for _, ok in results if ok)
    print(f"check_listener_packet: {passed}/{len(results)}")
    return 0 if passed == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
