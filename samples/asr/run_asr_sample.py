"""
ASR service sample script.

What this script does:
1. Uses the provided audio file `asr/sample_audio/demo_speech.wav`.
2. Checks the ASR service enable state.
3. Queries ASR by raw samples (JSON list of floats decoded from the wav).
4. Queries ASR by uploading the audio file.
5. Queries ASR through the OpenAI-compatible /v1/audio/transcriptions endpoint.

Before running:
- Ensure the audio file `sample_audio/demo_speech.wav` exists.
- Ensure ASR service is up and the models are prepared.
- Set HOST in asr_api.py if needed.
"""

from __future__ import annotations

import struct
import time
import wave
from pathlib import Path

from asr_api import (
    get_asr_enable,
    openai_transcriptions,
    query_asr_file,
    query_asr_sample,
)

SCRIPT_DIR = Path(__file__).resolve().parent
WAV_FILE = SCRIPT_DIR / "sample_audio" / "demo_speech.wav"


def wav_to_float_samples(file_path: Path) -> list[float]:
    """Read the 16-bit PCM wav and convert samples to floats in [-1, 1]."""
    with wave.open(str(file_path), "rb") as wav:
        frame_count = wav.getnframes()
        data = wav.readframes(frame_count)

    values = struct.unpack(f"<{frame_count}h", data[: frame_count * 2])
    return [value / 32768.0 for value in values]


def run_sample() -> None:
    if not WAV_FILE.exists():
        raise FileNotFoundError(
            f"Audio file not found: {WAV_FILE}\n"
            "Please put a demo audio file at asr/sample_audio/demo_speech.wav."
        )

    print(f"Using audio file: {WAV_FILE}")

    print("[1/5] check asr service enabled")
    resp = get_asr_enable()
    print(resp)
    if resp.get("code") != "ok" or not resp.get("data", {}).get("asr"):
        raise RuntimeError(f"ASR service is disabled: {resp}")

    try:
        print("[2/5] query by raw samples (JSON)")
        samples = wav_to_float_samples(WAV_FILE)
        # Round a bit to keep the JSON payload smaller.
        samples = [round(s, 5) for s in samples]
        resp = query_asr_sample(samples, hotwords="")
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"query_asr_sample failed: {resp}")
        print(f"sample query output: {resp.get('data', {}).get('output')}")

        print("[3/5] query by file upload")
        resp = query_asr_file(str(WAV_FILE), hotwords="")
        print(resp)
        if resp.get("code") != "ok":
            raise RuntimeError(f"query_asr_file failed: {resp}")
        print(f"file query output: {resp.get('data', {}).get('output')}")

        print("[4/5] openai-compatible transcription (json)")
        resp = openai_transcriptions(str(WAV_FILE), response_format="json")
        print(resp)
        text = resp.get("text") if isinstance(resp, dict) else resp
        if text is None:
            raise RuntimeError(f"openai_transcriptions failed: {resp}")
        print(f"openai json output: {text}")

        print("[5/5] openai-compatible transcription (text)")
        resp = openai_transcriptions(str(WAV_FILE), response_format="text")
        print(resp)

        print("Sample finished")
    finally:
        print("No instance to clean up for ASR service")


if __name__ == "__main__":
    run_sample()
