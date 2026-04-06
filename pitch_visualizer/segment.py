"""Break narrative text into at least three segments for storyboard panels."""

from __future__ import annotations

import re

import nltk


def _ensure_punkt() -> None:
    try:
        nltk.data.find("tokenizers/punkt")
    except LookupError:
        nltk.download("punkt", quiet=True)
    try:
        nltk.data.find("tokenizers/punkt_tab")
    except LookupError:
        try:
            nltk.download("punkt_tab", quiet=True)
        except Exception:
            pass


def split_into_scenes(text: str, min_segments: int = 3) -> list[str]:
    """
    Prefer sentence boundaries; fall back to semicolons, commas, or equal word chunks.
    """
    _ensure_punkt()
    raw = (text or "").strip()
    if not raw:
        return []

    try:
        from nltk.tokenize import sent_tokenize

        parts = [s.strip() for s in sent_tokenize(raw) if s.strip()]
    except Exception:
        parts = [p.strip() for p in re.split(r"(?<=[.!?])\s+", raw) if p.strip()]

    if len(parts) >= min_segments:
        return parts

    alt = [a.strip() for a in re.split(r"[\n;]+", raw) if a.strip()]
    if len(alt) >= min_segments:
        return alt

    bits = [b.strip() for b in re.split(r",\s*", raw) if b.strip()]
    if len(bits) >= min_segments:
        return bits

    words = raw.split()
    if not words:
        return [raw]
    n = min_segments
    chunk = max(1, (len(words) + n - 1) // n)
    out: list[str] = []
    for i in range(0, len(words), chunk):
        out.append(" ".join(words[i : i + chunk]))
    while len(out) < min_segments:
        out.append(out[-1])
    return out
