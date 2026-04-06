"""FastAPI service + static web UI for The Empathy Engine."""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .emotion import analyze_emotion
from .tts_synth import synthesize_to_wav
from .voice_map import params_for_emotion

STATIC_DIR = Path(__file__).resolve().parent / "static"
OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output" / "empathy_audio"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="The Empathy Engine", version="1.0.0")

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

app.mount(
    "/media/empathy",
    StaticFiles(directory=str(OUTPUT_DIR)),
    name="empathy_media",
)


class SynthesizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)


class SynthesizeMeta(BaseModel):
    emotion: str
    compound: float
    intensity: float
    rate_wpm: int
    volume: float


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    index_path = STATIC_DIR / "index.html"
    if index_path.is_file():
        return index_path.read_text(encoding="utf-8")
    return "<p>Missing static/index.html</p>"


@app.post("/api/synthesize")
def synthesize(body: SynthesizeRequest):
    try:
        result = analyze_emotion(body.text)
        params = params_for_emotion(result)
        audio_path = synthesize_to_wav(body.text, params, out_dir=OUTPUT_DIR)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e

    meta = SynthesizeMeta(
        emotion=result.label.value,
        compound=round(result.compound, 4),
        intensity=round(result.intensity, 4),
        rate_wpm=params.rate_wpm,
        volume=params.volume,
    )

    media_type = (
        "audio/mpeg" if audio_path.suffix.lower() == ".mp3" else "audio/wav"
    )

    return FileResponse(
        path=str(audio_path),
        media_type=media_type,
        filename=audio_path.name,
        headers={
            "X-Emotion": result.label.value,
            "X-Emotion-Compound": str(round(result.compound, 4)),
            "X-Voice-Rate": str(params.rate_wpm),
            "X-Voice-Volume": str(params.volume),
        },
    )


@app.post("/api/synthesize-web")
def synthesize_web(body: SynthesizeRequest):
    """
    Same synthesis as /api/synthesize, but returns a JSON payload with a same-origin URL
    to the saved file. The browser <audio> element loads that URL directly, which decodes
    more reliably than wrapping the file in a blob: URL from fetch.
    """
    try:
        result = analyze_emotion(body.text)
        params = params_for_emotion(result)
        audio_path = synthesize_to_wav(body.text, params, out_dir=OUTPUT_DIR)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e)) from e

    return JSONResponse(
        {
            "audio_url": f"/media/empathy/{audio_path.name}",
            "emotion": result.label.value,
            "compound": round(result.compound, 4),
            "intensity": round(result.intensity, 4),
            "rate_wpm": params.rate_wpm,
            "volume": params.volume,
            "format": audio_path.suffix.lower().lstrip("."),
        }
    )


@app.post("/api/analyze", response_model=SynthesizeMeta)
def analyze_only(body: SynthesizeRequest) -> SynthesizeMeta:
    result = analyze_emotion(body.text)
    params = params_for_emotion(result)
    return SynthesizeMeta(
        emotion=result.label.value,
        compound=round(result.compound, 4),
        intensity=round(result.intensity, 4),
        rate_wpm=params.rate_wpm,
        volume=params.volume,
    )
