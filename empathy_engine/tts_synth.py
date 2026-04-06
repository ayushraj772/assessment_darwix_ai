"""Synthesize speech using local pyttsx3 (rate + volume), with MP3 fallback when needed."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
import uuid
import wave
from pathlib import Path

import pyttsx3

from .voice_map import VoiceParams


def _is_riff_wav(path: Path) -> bool:
    try:
        return path.read_bytes()[:4] == b"RIFF"
    except OSError:
        return False


def _wav_has_pcm_audio(path: Path) -> bool:
    try:
        with wave.open(str(path), "rb") as w:
            return w.getnframes() > 0 and w.getsampwidth() > 0
    except (OSError, wave.Error):
        return False


def _convert_to_browser_wav(src: Path) -> Path:
    """
    macOS NSSpeechSynthesizer (used by pyttsx3) often writes AIFF-C data with a .wav
    name. Browsers need RIFF PCM WAVE; convert in place when needed.
    """
    if _is_riff_wav(src):
        return src

    dst = src.with_suffix(".pcm.tmp.wav")
    try:
        if sys.platform == "darwin":
            subprocess.run(
                [
                    "afconvert",
                    "-f",
                    "WAVE",
                    "-d",
                    "LEI16",
                    str(src),
                    str(dst),
                ],
                check=True,
                capture_output=True,
                text=True,
            )
        else:
            ffmpeg = shutil.which("ffmpeg")
            if not ffmpeg:
                raise RuntimeError(
                    "System TTS wrote a non-WAV file; install ffmpeg and ensure it is on PATH, "
                    "or run on macOS where afconvert is available."
                )
            subprocess.run(
                [ffmpeg, "-y", "-i", str(src), str(dst)],
                check=True,
                capture_output=True,
                text=True,
            )
    except subprocess.CalledProcessError as e:
        err = (e.stderr or e.stdout or "").strip() or str(e)
        raise RuntimeError(f"Could not convert speech audio to WAV: {err}") from e

    src.unlink(missing_ok=True)
    dst.rename(src)
    return src


def _fallback_gtts_mp3(
    text: str,
    params: VoiceParams,
    out_dir: Path,
    replace_path: Path | None = None,
) -> Path:
    """
    When OS speech writes header-only files (e.g. sandboxed / headless), Google TTS
    produces a browser-friendly MP3. Rate is approximated with slow=True for calmer voices.
    Volume is not available in gTTS.
    """
    from gtts import gTTS

    if replace_path is not None:
        out = replace_path.with_suffix(".mp3")
    else:
        out = out_dir / f"empathy_{uuid.uuid4().hex}.mp3"
    slow = params.rate_wpm < 175
    gTTS(text=text, lang="en", slow=slow).save(str(out))
    if not out.exists() or out.stat().st_size < 100:
        raise RuntimeError("Online TTS fallback produced no usable audio.")
    return out


def synthesize_to_wav(
    text: str,
    params: VoiceParams,
    out_dir: Path | None = None,
    out_path: Path | None = None,
) -> Path:
    """
    Generate playable audio: prefer local .wav (rate + volume). Returns a .wav path, or
    a .mp3 path when local synthesis yields no PCM frames (then gTTS is used).
    """
    clean = (text or "").strip()
    if not clean:
        clean = "No text provided."

    if out_path is not None:
        out_path = out_path.resolve()
        out_path.parent.mkdir(parents=True, exist_ok=True)
        target = out_path
        parent = out_path.parent
    else:
        if out_dir is None:
            out_dir = Path(tempfile.gettempdir()) / "empathy_engine_audio"
        out_dir.mkdir(parents=True, exist_ok=True)
        target = out_dir / f"empathy_{uuid.uuid4().hex}.wav"
        parent = out_dir

    engine = pyttsx3.init()
    try:
        engine.setProperty("rate", params.rate_wpm)
        engine.setProperty("volume", params.volume)

        engine.save_to_file(clean, str(target))
        engine.runAndWait()
    finally:
        try:
            engine.stop()
        except Exception:
            pass

    if not target.exists() or target.stat().st_size == 0:
        return _fallback_gtts_mp3(clean, params, parent, replace_path=target)

    _convert_to_browser_wav(target)

    if not target.exists() or target.stat().st_size == 0:
        return _fallback_gtts_mp3(clean, params, parent, replace_path=target)

    if not _wav_has_pcm_audio(target):
        try:
            target.unlink(missing_ok=True)
        except OSError:
            pass
        return _fallback_gtts_mp3(clean, params, parent, replace_path=target)

    return target
