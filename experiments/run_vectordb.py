"""Vector DB check: does Chroma's approximate search (HNSW) return the same top-4 as an exact
brute-force search, and how fast are they? Uses the cached Gemini vectors (no API calls).

    python experiments/run_vectordb.py
"""
import json
import time

import chromadb
import numpy as np

from common import RESULTS_DIR, gemini_embed, rank
from testset import QUESTIONS
from chunking import load_chunks

chunks = [d.page_content for d in load_chunks()]
docs = gemini_embed(chunks, "gemini-embedding-001", "RETRIEVAL_DOCUMENT")
queries = gemini_embed([q for q, _ in QUESTIONS], "gemini-embedding-001", "RETRIEVAL_QUERY")

# exact search with numpy: compare the question with EVERY vector
t = time.perf_counter()
for _ in range(100):
    exact = rank(queries, docs)[:, :4]
exact_ms = (time.perf_counter() - t) / 100 / len(queries) * 1000

# Chroma: HNSW graph index, cosine
client = chromadb.EphemeralClient()
col = client.create_collection("bench", metadata={"hnsw:space": "cosine"})
col.add(ids=[str(i) for i in range(len(chunks))], embeddings=docs.tolist())
t = time.perf_counter()
for _ in range(20):
    res = col.query(query_embeddings=queries.tolist(), n_results=4)
chroma_ms = (time.perf_counter() - t) / 20 / len(queries) * 1000
approx = np.array([[int(i) for i in ids] for ids in res["ids"]])

overlap = np.mean([len(set(a) & set(b)) / 4 for a, b in zip(exact, approx)])
out = {"vectors": len(chunks), "same top-4 as exact search": float(overlap),
       "exact numpy ms per query": round(exact_ms, 3), "chroma hnsw ms per query": round(chroma_ms, 3)}
print(out)
(RESULTS_DIR / "vectordb.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
