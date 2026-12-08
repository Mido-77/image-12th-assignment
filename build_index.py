"""Step 2 of RAG: Embed -> Store. Run once (and again whenever the docs change).

    python build_index.py            # text (needs the Gemini key) + images (local CLIP)
    python build_index.py --images   # only the images, no API key needed

Text chunks  -> Gemini embeddings (3072 numbers each) -> Chroma collection "mkdocs_text"
Screenshots  -> CLIP image embeddings (512 numbers)   -> Chroma collection "mkdocs_images"

They are two collections because vectors from two different models live in two
different "spaces": a Gemini vector and a CLIP vector cannot be compared.
"""
import sys
import time

from PIL import Image

from chunking import image_captions, load_chunks
from config import IMAGE_COLLECTION, IMG_DIR, TEXT_COLLECTION
from retrieval import COSINE, chroma_client, clip_model, text_store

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
    """Bonus 1: CLIP puts images and text in the SAME vector space, so a text question
    can be compared with a picture directly."""
    captions = image_captions()
    files = sorted(p for p in IMG_DIR.iterdir() if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif"})
    print(f"Embedding {len(files)} screenshots with CLIP (local, CPU)...")
    images = [Image.open(p).convert("RGB") for p in files]
    vectors = clip_model().encode(images, normalize_embeddings=True, batch_size=8)

    reset(IMAGE_COLLECTION)
    collection = chroma_client().get_or_create_collection(IMAGE_COLLECTION, metadata=COSINE)
    collection.add(
        ids=[p.name for p in files],
        embeddings=vectors.tolist(),
        documents=[p.name for p in files],
        metadatas=[{"file": p.name, **captions.get(p.name, {})} for p in files],
    )
    print(f"Image collection '{IMAGE_COLLECTION}': {collection.count()} vectors "
          f"({vectors.shape[1]} dimensions)")
    skipped = [p.name for p in IMG_DIR.iterdir() if p not in files]
    if skipped:
        print("  skipped (not a raster image):", ", ".join(skipped))


if __name__ == "__main__":
    if "--images" not in sys.argv:
        build_text_index()
    build_image_index()
