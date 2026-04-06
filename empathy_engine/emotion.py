"""Emotion classification from text using VADER compound scores."""

from dataclasses import dataclass
from enum import Enum

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer


class EmotionLabel(str, Enum):
    POSITIVE = "positive"
    NEGATIVE = "negative"
    NEUTRAL = "neutral"


@dataclass
class EmotionResult:
    label: EmotionLabel
    compound: float
    pos: float
    neg: float
    neu: float
    intensity: float  # 0..1 derived from |compound|


_ANALYZER = SentimentIntensityAnalyzer()

# Thresholds for 3-way split (tunable)
_POS_THRESHOLD = 0.05
_NEG_THRESHOLD = -0.05


def analyze_emotion(text: str) -> EmotionResult:
    if not text or not text.strip():
        return EmotionResult(
            label=EmotionLabel.NEUTRAL,
            compound=0.0,
            pos=0.0,
            neg=0.0,
            neu=1.0,
            intensity=0.0,
        )

    scores = _ANALYZER.polarity_scores(text.strip())
    compound = scores["compound"]

    if compound >= _POS_THRESHOLD:
        label = EmotionLabel.POSITIVE
    elif compound <= _NEG_THRESHOLD:
        label = EmotionLabel.NEGATIVE
    else:
        label = EmotionLabel.NEUTRAL

    # Intensity: scale how strongly we modulate voice (bonus: intensity scaling)
    intensity = min(1.0, abs(compound))

    return EmotionResult(
        label=label,
        compound=compound,
        pos=scores["pos"],
        neg=scores["neg"],
        neu=scores["neu"],
        intensity=intensity,
    )
