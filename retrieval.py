"""The models and the vector database, plus the two searches the agent's tool uses.

- Text search:  question -> Gemini embedding -> nearest chunks in Chroma (cosine)
- Image search: question -> gemini-embedding-2 (or CLIP) -> nearest screenshots in Chroma (cosine)

Everything is created once and cached (lru_cache), because loading a model or
opening the database on every question would be slow.
"""
from functools import lru_cache

import chromadb
from langchain_chroma import Chroma
from langchain_google_genai import GoogleGenerativeAIEmbeddings

from config import (CHROMA_DIR, EMBED_DIMS, EMBED_MODEL, IMAGE_COLLECTION, IMAGE_EMBEDDER, IMAGE_MIN_SCORE,
                    IMAGE_MODEL, IMG_DIR,
                    TEXT_COLLECTION, TOP_K)

COSINE = {"hnsw:space": "cosine"}   # Chroma's default is "l2"; we ask for cosine explicitly


@lru_cache
def text_embeddings() -> GoogleGenerativeAIEmbeddings:
    # embed_documents() uses task type RETRIEVAL_DOCUMENT, embed_query() uses RETRIEVAL_QUERY:
    # Gemini makes slightly different vectors for "a text to be found" and "a question".
    # output_dimensionality can keep only the first N of the 3072 numbers (Matryoshka training puts
    # the most important information first). Shorter vectors are NOT length 1, which is one more
    # reason we compare with cosine and not dot product (experiments/results/retrieval.md, part 4).
    return GoogleGenerativeAIEmbeddings(model=f"models/{EMBED_MODEL}", output_dimensionality=EMBED_DIMS)


@lru_cache
def chroma_client() -> chromadb.api.ClientAPI:
    return chromadb.PersistentClient(path=str(CHROMA_DIR))


@lru_cache
def text_store() -> Chroma:
    return Chroma(client=chroma_client(), collection_name=TEXT_COLLECTION,
                  embedding_function=text_embeddings(), collection_metadata=COSINE)


@lru_cache
def genai_client():
    from google import genai
    return genai.Client()


@lru_cache
def clip_model():
    from sentence_transformers import SentenceTransformer   # imported here: slow import (PyTorch)
    return SentenceTransformer(IMAGE_MODEL, device="cpu")


def embed_image(path) -> list[float]:
    """One screenshot -> one vector in the same space as text questions."""
    if IMAGE_EMBEDDER == "clip":
        from PIL import Image
        return clip_model().encode(Image.open(path).convert("RGB"), normalize_embeddings=True).tolist()
    from google.genai import types
    part = types.Part.from_bytes(data=path.read_bytes(), mime_type="image/png")
    return list(genai_client().models.embed_content(model=IMAGE_MODEL, contents=[part]).embeddings[0].values)


def embed_image_query(query: str) -> list[float]:
    if IMAGE_EMBEDDER == "clip":
        return clip_model().encode(query, normalize_embeddings=True).tolist()
    return list(genai_client().models.embed_content(model=IMAGE_MODEL, contents=[query]).embeddings[0].values)


@lru_cache
def image_collection():
    return chroma_client().get_or_create_collection(IMAGE_COLLECTION, metadata=COSINE)


def search_text(query: str, k: int = TOP_K) -> list[dict]:
    """Top-k chunks. Chroma returns a cosine *distance* (0 = same direction), so
    similarity = 1 - distance."""
    hits = text_store().similarity_search_with_score(query, k=k)
    return [{"text": doc.page_content, **doc.metadata, "score": round(1 - dist, 3)} for doc, dist in hits]


def search_images(query: str, k: int = 1, min_score: float = IMAGE_MIN_SCORE) -> list[dict]:
    """Screenshots whose vector is close to the vector of the question (same multimodal model)."""
    if image_collection().count() == 0:
        return []
    try:
        vector = embed_image_query(query)
    except Exception:          # the picture is a bonus: if its API call fails, answer with text only
        return []
    res = image_collection().query(query_embeddings=[vector], n_results=k)
    hits = []
    for meta, dist in zip(res["metadatas"][0], res["distances"][0]):
        score = round(1 - dist, 3)
        if score >= min_score:
            hits.append({**meta, "path": str(IMG_DIR / meta["file"]), "score": score})
    return hits


def format_context(text_hits: list[dict], image_hits: list[dict]) -> str:
    """What the LLM reads: each chunk with its source and link, then any matching screenshot."""
    parts = [f"Source: {h['source']} | {h['url']} | similarity {h['score']}\n{h['text']}" for h in text_hits]
    for h in image_hits:
        caption = f" ({h['alt']}, shown on {h['page']})" if h.get("alt") else ""
        parts.append(f"Related screenshot: img/{h['file']}{caption} | image similarity {h['score']}")
    return "\n\n---\n\n".join(parts) if parts else "Nothing relevant found in the MkDocs user guide."
