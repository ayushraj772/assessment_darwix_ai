"""Text-to-image via OpenAI Images API."""

from __future__ import annotations

import base64
import os
from pathlib import Path

import httpx
from openai import OpenAI


def generate_image_png(prompt: str, out_path: Path) -> Path:
    """
    Calls OpenAI image API; writes PNG to out_path.
    Requires OPENAI_API_KEY in the environment.
    """
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not set. Export it before generating storyboards."
        )

    model = os.environ.get("OPENAI_IMAGE_MODEL", "dall-e-3")
    client = OpenAI(api_key=api_key)
    out_path = out_path.resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    size = os.environ.get("OPENAI_IMAGE_SIZE", "1024x1024")
    kwargs: dict = {
        "model": model,
        "prompt": prompt[:4000],
        "n": 1,
    }
    if model.startswith("dall-e-3"):
        kwargs["size"] = size
        kwargs["quality"] = os.environ.get("OPENAI_IMAGE_QUALITY", "standard")
        kwargs["response_format"] = "url"
    elif model.startswith("dall-e-2"):
        kwargs["size"] = size if size in ("256x256", "512x512", "1024x1024") else "1024x1024"
        kwargs["response_format"] = "url"

    result = client.images.generate(**kwargs)
    data = result.data[0]

    if getattr(data, "url", None):
        r = httpx.get(data.url, timeout=120.0)
        r.raise_for_status()
        out_path.write_bytes(r.content)
        return out_path

    if getattr(data, "b64_json", None):
        out_path.write_bytes(base64.b64decode(data.b64_json))
        return out_path

    raise RuntimeError("Unexpected image API response (no url or b64_json).")
