# Darwix AI Intern Assessment

This repository implements **both** assessment challenges in Python:

1. **The Empathy Engine** — Detects sentiment in text, maps it to speech **rate** and **volume**, and synthesizes a playable **WAV** via `pyttsx3`.
2. **The Pitch Visualizer** — Splits narrative text into **at least three** segments, **engineers visually descriptive prompts** (not raw sentences), calls the **OpenAI Images API** once per panel, and renders a simple **HTML storyboard** with captions.

## Prerequisites

- **Python 3.11+** (tested with 3.13)
- macOS / Windows / Linux with a working system TTS backend (on macOS, enable spoken content / voices if audio is silent)
- **OpenAI API key** for the Pitch Visualizer (image generation)

## Setup

```bash
cd assignment_darwix
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # edit .env and set OPENAI_API_KEY for Challenge 2 (loaded automatically)
```

NLTK sentence tokenizers download automatically on first use (requires network once). On some macOS Python installs, NLTK downloads fail with SSL certificate errors; run Apple’s **Install Certificates** command that ships with your Python, or use a `venv` created after installing `certifi`.

## Challenge 1 — The Empathy Engine

### Web UI (bonus)

![The Empathy Engine web UI: sentiment line (e.g. positive, compound, rate, volume, format) and audio player](docs/empathy-engine-demo.png)

```bash
uvicorn empathy_engine.api:app --reload --port 8000
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000): enter text, click **Generate speech**, listen in the embedded player. Response headers include detected emotion and voice parameters.

### CLI

```bash
python -m empathy_engine "This is the best news ever!" -o ./out.wav
# or interactive:
python -m empathy_engine -o ./out.wav
```

### API

- `POST /api/synthesize` — JSON body `{"text":"..."}` → returns raw `audio/wav` or `audio/mpeg` (for `curl`/scripts)
- `POST /api/synthesize-web` — same input → JSON with `audio_url` (under `/media/empathy/...`); the web UI uses this so the `<audio>` tag loads a normal HTTP URL instead of a `blob:` URL (more reliable in Chrome)
- `POST /api/analyze` — JSON body `{"text":"..."}` → JSON with emotion + planned rate/volume (no audio)

### Design: emotion → voice

- **Classification:** [VADER](https://github.com/cjhutto/vaderSentiment) compound score → **positive** (≥ 0.05), **negative** (≤ -0.05), **neutral** (between).
- **Stretch — intensity scaling:** `intensity = min(1, |compound|)` scales how far settings deviate from baseline.
- **Parameters (two):**
  - **Rate (words per minute):** positive → faster; negative → slower; neutral → near baseline.
  - **Volume (0–1):** positive → slightly louder; negative → softer for a calmer delivery.

`pyttsx3` does not expose portable **pitch** control on all platforms; this submission satisfies the requirement with **rate** and **volume**, which are reliably adjustable.

On **macOS**, the system TTS stack often writes **AIFF-C** bytes even when the filename ends in `.wav`, which browsers cannot play as WAV. The engine automatically re-encodes to **PCM WAV** using **`afconvert`** when needed. On Linux, **`ffmpeg`** on `PATH` is used for the same step if required.

If local synthesis produces **no PCM samples** (common in **sandboxed** or **headless** environments), the service falls back to **gTTS** and returns an **MP3** (requires **internet**). Chrome and other browsers play that normally.

## Challenge 2 — The Pitch Visualizer

Export your key (or use a `.env` loader — for a quick test, `export` is enough):

```bash
export OPENAI_API_KEY=sk-...
uvicorn pitch_visualizer.app:app --reload --port 8001
```

Open [http://127.0.0.1:8001](http://127.0.0.1:8001), paste a **paragraph (several sentences)**, optionally edit the **visual style** string (user-selectable style — bonus), submit. The app returns an HTML page with one image per segment and the **original segment as the caption**.

Generated PNGs are stored under `output/storyboards/<session_id>/` and served at `/boards/...`.

### Design: segmentation & prompts

- **Segmentation:** Prefer `nltk.sent_tokenize`; if fewer than three segments, fall back to splitting on newlines/semicolons, then commas, then equal-sized **word chunks** so the pipeline always has enough panels for typical short inputs.
- **Prompt engineering:** Each segment is wrapped in a **storyboard panel** description: scene summary, cinematic wide shot, no on-image text, and a **repeated style phrase** for **visual consistency** across panels (bonus).

Optional environment variables: see `.env.example` (`OPENAI_IMAGE_MODEL`, `OPENAI_IMAGE_SIZE`, etc.).

## Repository layout

```
empathy_engine/     # Challenge 1 — API, CLI, static UI
pitch_visualizer/   # Challenge 2 — FastAPI + Jinja2 templates
output/             # Created at runtime (gitignored)
requirements.txt
README.md
```

## License

Assessment submission — use as needed for evaluation.
