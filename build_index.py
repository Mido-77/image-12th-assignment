"""Step 2 of RAG: Embed -> Store. Run once (and again whenever the docs change).

    python build_index.py            # text + images
    python build_index.py --images   # only the images

Text chunks -> gemini-embedding-001, 3072 numbers each     -> Chroma collection "mkdocs_text"
Screenshots -> gemini-embedding-2 (multimodal), 3072 numbers -> Chroma collection "mkdocs_images_gemini"
               (or CLIP, 512 numbers, with IMAGE_EMBEDDER=clip in .env)

They are two collections because vectors from two different models live in two
different "spaces": vectors from different models cannot be compared.

Free tier: every text counts as one request, and gemini-embedding-001 allows about
1000 per day. Building the index uses ~92, which is why we build it ONCE and keep it on disk.
"""
import sys
import time

from chunking import image_captions, load_chunks
from config import IMAGE_COLLECTION, IMAGE_MODEL, IMG_DIR, TEXT_COLLECTION
from retrieval import COSINE, chroma_client, embed_image, text_store

BATCH = 20   # chunks per request; small batches + waiting keeps us inside the free-tier limits


def reset(name: str):
    """Start from an empty collection so re-running never creates duplicates."""
    if name in [c.name for c in chroma_client().list_collections()]:
        chroma_client().delete_collection(name)


def build_text_index():
    chunks = load_chunks()
    reset(TEXT_COLLECTION)
    text_store.cache_clear()
    store = text_store()
    print(f"Embedding {len(chunks)} chunks with Gemini...")
    for start in range(0, len(chunks), BATCH):
        batch = chunks[start:start + BATCH]
        ids = [f"text-{i}" for i in range(start, start + len(batch))]
        for attempt in range(6):
            try:
                store.add_documents(batch, ids=ids)
                break
            except Exception as error:   # 429 = too many requests: wait and try again
                if "429" not in str(error) and "RESOURCE_EXHAUSTED" not in str(error):
                    raise
                wait = 20 * (attempt + 1)
                print(f"  rate limited, waiting {wait}s...")
                time.sleep(wait)
        else:
            raise RuntimeError("Still rate limited after several retries. Try again in a minute.")
        print(f"  {start + len(batch)}/{len(chunks)}")
    print(f"Text collection '{TEXT_COLLECTION}': {store._collection.count()} vectors\n")


def build_image_index():
    """Bonus 1: a multimodal model puts pictures and text in the SAME vector space,
    so a text question can be compared with a screenshot directly."""
    captions = image_captions()
    files = sorted(p for p in IMG_DIR.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg"})
    print(f"Embedding {len(files)} screenshots with {IMAGE_MODEL}...")
    vectors = []
    for p in files:
        for attempt in range(6):
            try:
                vectors.append(embed_image(p))
                break
            except Exception as error:
                if "429" not in str(error) and "503" not in str(error):
                    raise
                time.sleep(15 * (attempt + 1))
    reset(IMAGE_COLLECTION)
    collection = chroma_client().get_or_create_collection(IMAGE_COLLECTION, metadata=COSINE)
    collection.add(
        ids=[p.name for p in files],
        embeddings=vectors,
        documents=[p.name for p in files],
        metadatas=[{"file": p.name, **captions.get(p.name, {})} for p in files],
    )
    print(f"Image collection '{IMAGE_COLLECTION}': {collection.count()} vectors ({len(vectors[0])} dimensions)")
    skipped = [p.name for p in IMG_DIR.iterdir() if p not in files]
    if skipped:
        print("  skipped (not a raster image):", ", ".join(skipped))


if __name__ == "__main__":
    if "--images" not in sys.argv:
        build_text_index()
    build_image_index()
