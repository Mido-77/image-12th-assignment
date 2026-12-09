"""All settings in one place: paths, model names, collection names.

The Gemini API key is NOT here. It lives in the .env file (never committed),
and langchain-google-genai reads it from the GOOGLE_API_KEY variable.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).parent
load_dotenv(ROOT / ".env")

# --- Data: a snapshot of the MkDocs repo (docs/user-guide + docs/img) ---
DOCS_DIR = ROOT / "data" / "mkdocs" / "user-guide"
IMG_DIR = ROOT / "data" / "mkdocs" / "img"
DOCS_BASE_URL = "https://www.mkdocs.org/user-guide/"   # used to build links to the real pages

# --- Vector database (Chroma, saved to a local folder) ---
CHROMA_DIR = ROOT / "chroma_db"
TEXT_COLLECTION = "mkdocs_text"      # Gemini text embeddings of the guide chunks

# --- Models ---
CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-3.5-flash-lite")   # chosen in experiments/run_agents.py (12/12, fastest)
EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
EMBED_DIMS = 3072   # full size. 768 is 4x smaller and lost only 1/36 questions at rank 1: worth it at millions
                    # of chunks, not for our 92 (1.1 MB). See experiments/results/retrieval.md, part 6.

# Bonus 1, screenshots. "gemini" = gemini-embedding-2 (API, multimodal): found the right screenshot
# 90% of the time vs 50% for CLIP (experiments/results/images.md). "clip" = local CLIP, kept for comparison.
IMAGE_EMBEDDER = os.getenv("IMAGE_EMBEDDER", "gemini")
IMAGE_MODEL = {"gemini": "gemini-embedding-2", "clip": "clip-ViT-B-32"}[IMAGE_EMBEDDER]
IMAGE_COLLECTION = f"mkdocs_images_{IMAGE_EMBEDDER}"   # one collection per model: their vectors can't be mixed
# Similarity needed before a screenshot is attached, picked in experiments/run_images.py
# (the threshold that best separates "a screenshot answers this" from "no screenshot needed").
IMAGE_MIN_SCORE = {"gemini": 0.42, "clip": 0.27}[IMAGE_EMBEDDER]

# --- Chunking ---
MAX_CHUNK_CHARS = 2000   # sections longer than this are split into smaller pieces
MIN_CHUNK_CHARS = 100    # a page intro shorter than this is merged into the next section
TOP_K = 4                # how many text chunks the search tool returns (see experiments, part 5)


def output_dir() -> Path:
    path = ROOT / "outputs"
    path.mkdir(exist_ok=True)
    return path
