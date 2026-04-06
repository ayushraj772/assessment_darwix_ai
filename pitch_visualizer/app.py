"""FastAPI app: generate multi-panel storyboard HTML."""

from __future__ import annotations

import uuid

from dotenv import load_dotenv

load_dotenv()
from pathlib import Path

from fastapi import FastAPI, Form, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, ValidationError

from .images import generate_image_png
from .prompts import engineer_prompt
from .segment import split_into_scenes

DEFAULT_STYLE = (
    "digital illustration, consistent warm palette, soft cinematic lighting"
)

BASE = Path(__file__).resolve().parent
TEMPLATES = Jinja2Templates(directory=str(BASE / "templates"))
OUTPUT_ROOT = Path(__file__).resolve().parent.parent / "output" / "storyboards"
OUTPUT_ROOT.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="The Pitch Visualizer", version="1.0.0")
app.mount("/boards", StaticFiles(directory=str(OUTPUT_ROOT)), name="boards")


class GenerateRequest(BaseModel):
    text: str = Field(..., min_length=10, max_length=8000)
    style: str = Field(default=DEFAULT_STYLE, max_length=500)


def _build_storyboard(text: str, style: str) -> tuple[list[dict], str]:
    segments = split_into_scenes(text.strip())
    if len(segments) < 3:
        raise HTTPException(
            status_code=400,
            detail="Could not split text into at least three segments; add more sentences or clauses.",
        )

    session = uuid.uuid4().hex
    session_dir = OUTPUT_ROOT / session
    session_dir.mkdir(parents=True, exist_ok=True)

    panels: list[dict] = []
    for i, seg in enumerate(segments):
        prompt = engineer_prompt(seg, style, i, len(segments))
        img_path = session_dir / f"panel_{i + 1}.png"
        try:
            generate_image_png(prompt, img_path)
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e)) from e
        panels.append(
            {
                "index": i + 1,
                "text": seg,
                "prompt": prompt,
                "image_url": f"/boards/{session}/{img_path.name}",
            }
        )
    return panels, session


@app.get("/", response_class=HTMLResponse)
def form(request: Request):
    return TEMPLATES.TemplateResponse(request, "form.html")


@app.post("/generate", response_class=HTMLResponse)
def generate_form(
    request: Request,
    text: str = Form(...),
    style: str = Form(default=DEFAULT_STYLE),
):
    try:
        body = GenerateRequest(text=text, style=style.strip() or DEFAULT_STYLE)
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=e.errors()) from e

    panels, _ = _build_storyboard(body.text, body.style)
    return TEMPLATES.TemplateResponse(
        request,
        "storyboard.html",
        {"panels": panels, "style": body.style},
    )
