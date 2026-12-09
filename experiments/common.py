"""Shared tools for the experiments: embedding with a disk cache, relevance, metrics.

The cache (experiments/cache/, not committed) stores every vector we get from Gemini,
so re-running an experiment costs no API quota and gives identical numbers.
"""
import hashlib
import pickle
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from chunking import clean_markdown  # noqa: E402
import config  # noqa: E402,F401  (loads the .env file)

CACHE_DIR = Path(__file__).parent / "cache"
CACHE_DIR.mkdir(exist_ok=True)
RESULTS_DIR = Path(__file__).parent / "results"
RESULTS_DIR.mkdir(exist_ok=True)


# ------------------------------------------------------------- embedding ---

class Cache:
    def __init__(self, name: str):
        self.path = CACHE_DIR / f"{re.sub(r'[^\w.-]', '_', name)}.pkl"
        self.data = pickle.loads(self.path.read_bytes()) if self.path.exists() else {}

    @staticmethod
    def key(text: str) -> str:
        return hashlib.sha1(text.encode("utf-8")).hexdigest()

    def missing(self, texts):
        return [t for t in dict.fromkeys(texts) if self.key(t) not in self.data]

    def save(self):
        self.path.write_bytes(pickle.dumps(self.data))


def gemini_embed(texts: list[str], model: str = "gemini-embedding-001", task: str | None = None) -> np.ndarray:
    """Embed with the Gemini API (batches of 50, waits and retries on rate limits)."""
    from google import genai
    from google.genai import types
    cache = Cache(f"{model}__{task}")
    todo = cache.missing(texts)
    # gemini-embedding-2 is multimodal: a list of contents becomes ONE combined vector,
    # so it must get one text per request. gemini-embedding-001 accepts batches.
    size = 1 if model == "gemini-embedding-2" else 50
    if todo:
        client = genai.Client()
        for start in range(0, len(todo), size):
            batch = todo[start:start + size]
            for attempt in range(8):
                try:
                    res = client.models.embed_content(
                        model=model, contents=batch,
                        config=types.EmbedContentConfig(task_type=task) if task else None)
                    assert len(res.embeddings) == len(batch), "one vector per text expected"
                    break
                except Exception as error:
                    if not any(code in str(error) for code in ("429", "RESOURCE_EXHAUSTED", "503")):
                        raise
                    if "PerDay" in str(error):   # the DAILY free quota is used up: waiting won't help
                        raise RuntimeError(f"daily free quota of {model} used up (resets in ~24h)")
                    wait = 15 * (attempt + 1)
                    print(f"    rate limited ({str(error)[:40]}...), waiting {wait}s")
                    time.sleep(wait)
            else:
                raise RuntimeError("rate limited too many times")
            for text, emb in zip(batch, res.embeddings):
                cache.data[cache.key(text)] = np.array(emb.values, dtype=np.float32)
            cache.save()
            if (start + size) % 50 == 0 or start + size >= len(todo):
                print(f"    {model} [{task}]: embedded {min(start + size, len(todo))}/{len(todo)} new texts")
    return np.stack([cache.data[cache.key(t)] for t in texts])


_LOCAL_MODELS = {}


def local_embed(texts: list[str], model: str, prefix: str = "") -> np.ndarray:
    """Embed with a local sentence-transformers model (runs on the CPU, no API)."""
    from sentence_transformers import SentenceTransformer
    cache = Cache(f"{model}__{prefix.strip()}")
    todo = cache.missing([prefix + t for t in texts])
    if todo:
        if model not in _LOCAL_MODELS:
            _LOCAL_MODELS[model] = SentenceTransformer(model, device="cpu")
        vectors = _LOCAL_MODELS[model].encode(todo, batch_size=16, show_progress_bar=False)
        for text, vec in zip(todo, vectors):
            cache.data[cache.key(text)] = np.asarray(vec, dtype=np.float32)
        cache.save()
    return np.stack([cache.data[cache.key(prefix + t)] for t in texts])


# ------------------------------------------------------------- relevance ---

def normalize(text: str) -> str:
    """For JUDGING only: clean the markup, drop brackets, collapse spaces, lowercase."""
    text = clean_markdown(text).replace("[", "").replace("]", "")
    return re.sub(r"\s+", " ", text).lower()


def relevance(chunks: list[str], questions) -> list[set[int]]:
    """For each question, the ids of the chunks that contain one of its evidence phrases."""
    normed = [normalize(c) for c in chunks]
    out = []
    for _, evidence in questions:
        ev = [re.sub(r"\s+", " ", e).lower() for e in evidence]
        out.append({i for i, t in enumerate(normed) if any(e in t for e in ev)})
    return out


# --------------------------------------------------------------- ranking ---

def rank(query_vecs: np.ndarray, doc_vecs: np.ndarray, metric: str = "cosine") -> np.ndarray:
    """Return, for every query, the doc ids ordered best-first (exact search)."""
    q, d = query_vecs.astype(np.float64), doc_vecs.astype(np.float64)
    if metric == "cosine":
        scores = (q / np.linalg.norm(q, axis=1, keepdims=True)) @ (d / np.linalg.norm(d, axis=1, keepdims=True)).T
    elif metric == "dot":
        scores = q @ d.T
    elif metric == "l2":
        scores = -np.linalg.norm(q[:, None, :] - d[None, :, :], axis=2)
    elif metric == "l1":
        scores = -np.abs(q[:, None, :] - d[None, :, :]).sum(axis=2)
    else:
        raise ValueError(metric)
    return np.argsort(-scores, axis=1)


def cosine_scores(query_vecs, doc_vecs):
    q = query_vecs / np.linalg.norm(query_vecs, axis=1, keepdims=True)
    d = doc_vecs / np.linalg.norm(doc_vecs, axis=1, keepdims=True)
    return q @ d.T


def metrics(rankings: np.ndarray, relevant: list[set[int]], chunks: list[str], k: int = 4) -> dict:
    """Hit@1, Hit@k, MRR@10 and the size of the context we would send to the LLM."""
    hit1 = hitk = mrr = 0.0
    for order, rel in zip(rankings, relevant):
        order = list(order)
        hit1 += order[0] in rel
        hitk += any(i in rel for i in order[:k])
        for pos, i in enumerate(order[:10], 1):
            if i in rel:
                mrr += 1 / pos
                break
    n = len(relevant)
    context_chars = np.mean([sum(len(chunks[i]) for i in order[:k]) for order in rankings])
    return {"Hit@1": hit1 / n, f"Hit@{k}": hitk / n, "MRR@10": mrr / n,
            "context tokens": int(context_chars / 4)}   # rule of thumb: 1 token ~ 4 characters


def table(rows: list[dict], columns: list[str]) -> str:
    """A Markdown table; floats shown as percentages except MRR."""
    def fmt(col, v):
        if isinstance(v, float):
            percent = col.startswith("Hit") or "found" in col or "accuracy" in col
            return f"{v:.0%}" if percent else (f"{v:.1f}" if "seconds" in col else f"{v:.3f}")
        return str(v)
    lines = ["| " + " | ".join(columns) + " |", "|" + "---|" * len(columns)]
    lines += ["| " + " | ".join(fmt(c, r.get(c, "")) for c in columns) + " |" for r in rows]
    return "\n".join(lines)
