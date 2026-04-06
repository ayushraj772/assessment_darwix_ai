"""Visually descriptive prompts for image generation (not raw sentences)."""


def engineer_prompt(segment: str, style: str, panel_index: int, total: int) -> str:
    """
    Turn a narrative fragment into a scene description suitable for an image model.
    Adds composition, lighting, and consistent style hints (visual consistency bonus).
    """
    s = segment.strip().rstrip(".")
    style = (style or "digital illustration, soft cinematic lighting").strip()

    return (
        f"Storyboard panel {panel_index + 1} of {total}. "
        f"Scene: {s}. "
        f"Wide cinematic shot, clear focal subject, readable silhouettes, rich environment detail, "
        f"no text, no captions, no watermark. "
        f"Art style: {style}."
    )
