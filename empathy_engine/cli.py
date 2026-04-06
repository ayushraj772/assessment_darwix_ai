"""CLI: read text, detect emotion, synthesize WAV."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .emotion import analyze_emotion
from .tts_synth import synthesize_to_wav
from .voice_map import params_for_emotion


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Empathy Engine: emotion-aware TTS to WAV (rate + volume)."
    )
    parser.add_argument(
        "text",
        nargs="?",
        help="Text to speak (omit to type interactively)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output .wav path (default: ./empathy_output.wav)",
    )
    args = parser.parse_args(argv)

    text = args.text
    if not text:
        text = input("Enter text to synthesize: ").strip()
    if not text:
        print("No text provided.", file=sys.stderr)
        return 1

    result = analyze_emotion(text)
    params = params_for_emotion(result)
    out = args.output or Path("empathy_output.wav")
    out.parent.mkdir(parents=True, exist_ok=True)

    written = synthesize_to_wav(text, params, out_path=out)

    print(f"Emotion: {result.label.value} (compound={result.compound:.3f}, intensity={result.intensity:.3f})")
    print(f"Voice: rate={params.rate_wpm} wpm, volume={params.volume}")
    print(f"Wrote: {written.resolve()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
