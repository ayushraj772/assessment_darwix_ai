"""Map detected emotion + intensity to TTS parameters (rate, volume)."""

from dataclasses import dataclass

from .emotion import EmotionLabel, EmotionResult


@dataclass
class VoiceParams:
    """pyttsx3-friendly settings. Rate is words-per-minute; volume 0.0–1.0."""

    rate_wpm: int
    volume: float


# Baseline (neutral delivery)
_BASE_RATE = 180
_BASE_VOLUME = 0.85

# Min/max bounds for stability
_MIN_RATE = 120
_MAX_RATE = 240
_MIN_VOL = 0.45
_MAX_VOL = 1.0


def params_for_emotion(result: EmotionResult) -> VoiceParams:
    """
    Emotion-to-voice mapping:
    - Positive: slightly faster, fuller volume (enthusiasm).
    - Negative: slower, softer (calm / de-escalation).
    - Neutral: near baseline.

    Intensity scales how far we move from baseline (stretch goal).
    """
    t = result.intensity
    label = result.label

    if label == EmotionLabel.POSITIVE:
        rate = _BASE_RATE + int(35 * t)
        vol = _BASE_VOLUME + (0.12 * t)
    elif label == EmotionLabel.NEGATIVE:
        rate = _BASE_RATE - int(45 * t)
        vol = _BASE_VOLUME - (0.2 * t)
    else:
        rate = _BASE_RATE + int(8 * (result.compound))
        vol = _BASE_VOLUME

    rate = max(_MIN_RATE, min(_MAX_RATE, rate))
    vol = max(_MIN_VOL, min(_MAX_VOL, vol))

    return VoiceParams(rate_wpm=rate, volume=round(vol, 2))
