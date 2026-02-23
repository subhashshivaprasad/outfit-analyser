from __future__ import annotations
import os
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

from services.outfit_analyzer import analyze_outfit
from services.image_generator import generate_outfit_image

# Load environment variables from .env file
load_dotenv()

BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"

MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "image/jpg"}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup / shutdown lifecycle."""
    gemini_key = os.getenv("GEMINI_API_KEY", "")
    nano_key = os.getenv("NANO_BANANA_API_KEY", "")

    if not gemini_key or gemini_key == "your_gemini_api_key_here":
        print("⚠️  GEMINI_API_KEY not set – running in DEMO mode (mock analysis)")
    else:
        print("✅ Gemini Vision API configured")

    if not nano_key or nano_key == "your_nano_banana_api_key_here":
        print("⚠️  NANO_BANANA_API_KEY not set – image generation may use Gemini or demo mode")
    else:
        print("✅ Nano Banana API configured")

    yield


app = FastAPI(
    title="Outfit Match Analyser",
    description="AI-powered outfit compatibility analyser with style suggestions and image generation",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


# ── Request / Response Models ───────────────────────────────────────────────

class GenerateImageRequest(BaseModel):
    prompt: str


class AnalysisResponse(BaseModel):
    is_match: bool
    match_score: int
    detected_items: list
    color_palette: list
    style_category: str
    style_analysis: str
    issues: list
    suggestions: str
    suggested_outfit_prompt: str
    demo_mode: bool = False


# ── Routes ──────────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def root():
    """Serve the main SPA."""
    index_path = STATIC_DIR / "index.html"
    return HTMLResponse(content=index_path.read_text(encoding="utf-8"))


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {
        "status": "ok",
        "gemini_configured": bool(
            os.getenv("GEMINI_API_KEY") and
            os.getenv("GEMINI_API_KEY") != "your_gemini_api_key_here"
        ),
        "nano_banana_configured": bool(
            os.getenv("NANO_BANANA_API_KEY") and
            os.getenv("NANO_BANANA_API_KEY") != "your_nano_banana_api_key_here"
        ),
    }


@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...)):
    """
    Analyse an outfit image.
    Returns JSON with match score, detected items, style analysis, and suggestions.
    """
    # Validate content type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {file.content_type}. Use JPEG, PNG, or WebP."
        )

    # Read and validate size
    image_bytes = await file.read()
    if len(image_bytes) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File too large. Maximum size is 10 MB."
        )

    demo_mode = not bool(
        os.getenv("GEMINI_API_KEY") and
        os.getenv("GEMINI_API_KEY") != "your_gemini_api_key_here"
    )

    analysis = await analyze_outfit(image_bytes, file.filename or "upload")
    analysis["demo_mode"] = demo_mode

    return JSONResponse(content=analysis)


@app.post("/api/generate-image")
async def generate_image(request: GenerateImageRequest):
    """
    Generate an outfit image from a text prompt using Nano Banana API.
    Returns base64-encoded PNG image.
    """
    if not request.prompt or len(request.prompt.strip()) < 10:
        raise HTTPException(
            status_code=400,
            detail="Prompt too short. Please provide a detailed outfit description."
        )

    result = await generate_outfit_image(request.prompt)
    return JSONResponse(content=result)
