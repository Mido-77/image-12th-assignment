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
IMAGE_COLLECTION = "mkdocs_images"   # CLIP embeddings of the screenshots (bonus 1)

# --- Models ---
CHAT_MODEL = os.getenv("GEMINI_CHAT_MODEL", "gemini-2.5-flash")
EMBED_MODEL = os.getenv("GEMINI_EMBED_MODEL", "gemini-embedding-001")
CLIP_MODEL = "clip-ViT-B-32"          # runs locally on the CPU, no API key needed

# --- Chunking ---
MAX_CHUNK_CHARS = 2000   # sections longer than this are split into smaller pieces
TOP_K = 4                # how many text chunks the search tool returns
IMAGE_MIN_SCORE = 0.31   # CLIP text-to-image similarity needed to attach a screenshot (chosen from test scores)


def output_dir() -> Path:
    path = ROOT / "outputs"
    path.mkdir(exist_ok=True)
    return path
