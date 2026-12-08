"""Compare the retrieval design choices on the labelled test set.

    python experiments/run_retrieval.py

Every experiment changes ONE thing and keeps the rest at our final choice:
heading chunks with heading path (2000 chars) + cleaning + gemini-embedding-001
with task types + cosine + k=4.

Writes experiments/results/retrieval.md (+ .json) and charts (.png).
"""
import json
import re
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from rank_bm25 import BM25Okapi

from common import (RESULTS_DIR, cosine_scores, gemini_embed, local_embed, metrics, rank, relevance, table)
from testset import OFF_TOPIC, QUESTIONS
from chunking import DOCS_DIR, clean_markdown, load_chunks

QUERIES = [q for q, _ in QUESTIONS]
K = 4


# ------------------------------------------------------------- chunkers ---

def ours(**kw):
    return [d.page_content for d in load_chunks(**kw)]


def pages_clean():
    return [clean_markdown(p.read_text(encoding="utf-8")) for p in sorted(DOCS_DIR.glob("*.md"))]


def fixed_size(size, overlap):
    out = []
    for page in pages_clean():
        step = size - overlap
        out += [page[i:i + size] for i in range(0, max(len(page) - overlap, 1), step)]
    return [c for c in out if c.strip()]


def recursive(size, overlap):
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    splitter = RecursiveCharacterTextSplitter(chunk_size=size, chunk_overlap=overlap)
    return [c for page in pages_clean() for c in splitter.split_text(page)]


# ------------------------------------------------------------ embedders ---

def gem(model="gemini-embedding-001", tasks=True):
    def embed(chunks, queries):
        d = gemini_embed(chunks, model, "RETRIEVAL_DOCUMENT" if tasks else None)
        q = gemini_embed(queries, model, "RETRIEVAL_QUERY" if tasks else None)
        return d, q
    return embed


def local(model, doc_prefix="", query_prefix=""):
    def embed(chunks, queries):
        return local_embed(chunks, model, doc_prefix), local_embed(queries, model, query_prefix)
    return embed


GEMINI = gem()


def evaluate(name, chunks, embed=GEMINI, metric="cosine", k=K, extra=None):
    docs, queries = embed(chunks, QUERIES)
    order = rank(queries, docs, metric)
    row = {"Option": name, "chunks": len(chunks), "avg chunk chars": int(np.mean([len(c) for c in chunks])),
           **metrics(order, relevance(chunks, QUESTIONS), chunks, k), **(extra or {})}
    print(f"  {name:45} Hit@1 {row['Hit@1']:.0%}  Hit@{k} {row[f'Hit@{k}']:.0%}  MRR {row['MRR@10']:.3f}")
    return row, order, docs, queries


def tokenize(text):
    return re.findall(r"[a-z0-9_]+", text.lower())


def bm25_rank(chunks, queries):
    bm25 = BM25Okapi([tokenize(c) for c in chunks])
    return np.array([np.argsort(-bm25.get_scores(tokenize(q))) for q in queries])


def rrf(*rankings, c=60):
    """Reciprocal Rank Fusion: score = sum of 1/(60 + position) over the rankings."""
    n_q, n_d = rankings[0].shape
    fused = np.zeros((n_q, n_d))
    for r in rankings:
        for qi in range(n_q):
            fused[qi, r[qi]] += 1 / (c + np.arange(1, n_d + 1))
    return np.argsort(-fused, axis=1)


def main():
    results = {}
    previous_path = RESULTS_DIR / "retrieval.json"
    previous = json.loads(previous_path.read_text(encoding="utf-8")) if previous_path.exists() else {}
    base_chunks = ours()

    # ---------------------------------------------------------------- 1. chunking
    print("\n1. Chunking method")
    rows = []
    for name, chunks in [
        ("Whole page (1 chunk per page)", pages_clean()),
        ("Fixed size 500 chars, overlap 50", fixed_size(500, 50)),
        ("Fixed size 1000 chars, overlap 100", fixed_size(1000, 100)),
        ("Recursive splitter 1000, overlap 100", recursive(1000, 100)),
        ("Headings, no heading path", ours(breadcrumb=False)),
        ("Headings + path, max 1000", ours(max_chars=1000)),
        ("**Headings + path, max 2000 (ours)**", base_chunks),
        ("Headings + path, max 4000", ours(max_chars=4000)),
        ("Headings + path, max 2000, no overlap", ours(overlap=False)),
        ("Headings + path, max 2000, tiny page intros kept alone", ours(min_chars=0)),
    ]:
        rows.append(evaluate(name, chunks)[0])
    results["chunking"] = rows

    # ---------------------------------------------------------------- 2. cleaning
    print("\n2. Cleaning")
    results["cleaning"] = [evaluate("Raw Markdown (no cleaning)", ours(clean=False))[0],
                           evaluate("**Cleaned (ours)**", base_chunks)[0]]

    # ---------------------------------------------------------------- 3. embedding models
    print("\n3. Embedding model")
    rows = []
    models = [
        ("**gemini-embedding-001 + task types (ours)**", GEMINI, "API", 3072),
        ("gemini-embedding-001, no task types", gem(tasks=False), "API", 3072),
        ("gemini-embedding-2 + task types", gem("gemini-embedding-2"), "API", 3072),
        ("bge-base-en-v1.5", local("BAAI/bge-base-en-v1.5", "",
                                   "Represent this sentence for searching relevant passages: "), "local", 768),
        ("bge-small-en-v1.5", local("BAAI/bge-small-en-v1.5", "",
                                    "Represent this sentence for searching relevant passages: "), "local", 384),
        ("all-MiniLM-L6-v2", local("sentence-transformers/all-MiniLM-L6-v2"), "local", 384),
    ]
    model_vectors = {}
    for name, embed, where, dims in models:
        row, order, d, q = evaluate(name, base_chunks, embed, extra={"runs": where, "dims": dims})
        rows.append(row)
        model_vectors[name] = (d, q)

    # keyword and hybrid search
    rel = relevance(base_chunks, QUESTIONS)
    bm = bm25_rank(base_chunks, QUERIES)
    rows.append({"Option": "BM25 keyword search (no embeddings)", "runs": "local", "dims": "-",
                 "chunks": len(base_chunks), **metrics(bm, rel, base_chunks, K)})
    gem_order = rank(model_vectors[models[0][0]][1], model_vectors[models[0][0]][0])
    rows.append({"Option": "Hybrid: Gemini + BM25 (RRF)", "runs": "API+local", "dims": 3072,
                 "chunks": len(base_chunks), **metrics(rrf(gem_order, bm), rel, base_chunks, K)})
    for r in rows[-2:]:
        print(f"  {r['Option']:45} Hit@1 {r['Hit@1']:.0%}  Hit@{K} {r[f'Hit@{K}']:.0%}  MRR {r['MRR@10']:.3f}")

    # speed of embedding ONE new question (not cached)
    probe = f"how do I change the theme? {time.time()}"
    from common import gemini_embed as ge, local_embed as le
    old_ms = {r["Option"]: r.get("ms per query") for r in previous.get("models", [])}
    for row, (name, embed, where, dims) in zip(rows, models):
        t = time.time()
        try:
          if where == "API":
            ge([probe + name], "gemini-embedding-2" if "embedding-2" in name else "gemini-embedding-001",
               None if "no task" in name else "RETRIEVAL_QUERY")
          else:
            model = {"bge-base": "BAAI/bge-base-en-v1.5", "bge-small": "BAAI/bge-small-en-v1.5"}
            key = next((v for k, v in model.items() if k in name), "sentence-transformers/all-MiniLM-L6-v2")
            le([probe + name + " warm-up"], key)       # first call loads the model from disk: not timed
            t = time.time()
            le([probe + name], key)
          row["ms per query"] = int((time.time() - t) * 1000)
        except RuntimeError:   # daily free quota used up: keep the timing measured in an earlier run
            row["ms per query"] = old_ms.get(name, "n/a")
    results["models"] = rows

    # ---------------------------------------------------------------- 4. distance metric
    print("\n4. Distance metric")
    d, q = model_vectors[models[0][0]]
    rows = []
    for dims in (3072, 256):
        dd, qq = d[:, :dims], q[:, :dims]
        norm = float(np.mean(np.linalg.norm(dd, axis=1)))
        for metric in ("cosine", "dot", "l2", "l1"):
            m = metrics(rank(qq, dd, metric), rel, base_chunks, K)
            rows.append({"Option": f"{dims} dims, {metric}", "avg vector length": round(norm, 3), **m})
            print(f"  {dims} dims {metric:6} length {norm:.3f}  Hit@1 {m['Hit@1']:.0%}  MRR {m['MRR@10']:.3f}")
    # do cosine, dot and L2 give the same ORDER on the full normalized vectors?
    orders = {m: rank(q, d, m)[:, :10] for m in ("cosine", "dot", "l2")}
    results["metric_same_order_3072"] = bool(np.array_equal(orders["cosine"], orders["dot"]) and
                                             np.array_equal(orders["cosine"], orders["l2"]))
    results["metrics"] = rows

    # ---------------------------------------------------------------- 5. top-k
    print("\n5. Top-k")
    order = rank(q, d)
    rows = []
    multi = [i for i, r in enumerate(rel) if len(r) >= 2]   # answer spread over 2+ chunks
    for k in range(1, 11):
        m = metrics(order, rel, base_chunks, k)
        all_found = np.mean([rel[i] <= set(order[i][:k]) for i in multi])
        rows.append({"k": k, "Hit@k": m[f"Hit@{k}"], "all parts found (multi-chunk questions)": float(all_found),
                     "context tokens": m["context tokens"]})
    results["topk"] = rows
    results["multi_chunk_questions"] = [QUERIES[i] for i in multi]
    print("  " + "  ".join(f"k={r['k']}:{r['Hit@k']:.0%}/{r['all parts found (multi-chunk questions)']:.0%}" for r in rows))

    # ---------------------------------------------------------------- 6. vector size
    print("\n6. Embedding size (Matryoshka truncation of gemini-embedding-001)")
    rows = []
    for dims in (3072, 1536, 768, 256, 128):
        m = metrics(rank(q[:, :dims], d[:, :dims]), rel, base_chunks, K)
        rows.append({"Option": f"{dims} dims", "dims": dims, "KB per vector": round(dims * 4 / 1024, 1),
                     "index size (92 chunks)": f"{dims * 4 * len(base_chunks) / 1024:.0f} KB",
                     "per 1M chunks": f"{dims * 4 / 1024:.1f} GB", **m})
        print(f"  {dims:5} dims  Hit@1 {m['Hit@1']:.0%}  Hit@4 {m['Hit@4']:.0%}  MRR {m['MRR@10']:.3f}")
    results["dims"] = rows
    # Is local truncation the same as asking the API for 768 dims?
    from google import genai
    from google.genai import types
    try:
        client = genai.Client()
        api768 = np.array(client.models.embed_content(
            model="gemini-embedding-001", contents=[QUERIES[0]],
            config=types.EmbedContentConfig(task_type="RETRIEVAL_QUERY", output_dimensionality=768)).embeddings[0].values)
        results["truncation_vs_api_cosine"] = float(cosine_scores(q[:1, :768], api768[None, :])[0, 0])
        results["api768_length"] = float(np.linalg.norm(api768))
    except Exception:          # daily quota used up: keep the values measured in an earlier run
        results["truncation_vs_api_cosine"] = previous["truncation_vs_api_cosine"]
        results["api768_length"] = previous["api768_length"]
    print(f"  cosine(local truncation, API 768) = {results['truncation_vs_api_cosine']:.4f}, "
          f"API 768 vector length = {results['api768_length']:.3f}")

    # ---------------------------------------------------------------- 7. scores on / off topic
    print("\n7. Best score for on-topic vs off-topic questions")
    off = gemini_embed(OFF_TOPIC, "gemini-embedding-001", "RETRIEVAL_QUERY")
    on_best = cosine_scores(q, d).max(axis=1)
    off_best = cosine_scores(off, d).max(axis=1)
    results["score_gap"] = {"on-topic best (mean)": float(on_best.mean()), "on-topic best (min)": float(on_best.min()),
                            "off-topic best (mean)": float(off_best.mean()), "off-topic best (max)": float(off_best.max()),
                            "off-topic": {qq: float(s) for qq, s in zip(OFF_TOPIC, off_best)}}
    print("  ", {k: v for k, v in results["score_gap"].items() if k != "off-topic"})

    # ---------------------------------------------------------------- per-question detail
    order = rank(q, d)
    results["per_question"] = [
        {"question": qq, "relevant": sorted(r), "rank of first relevant":
            next((p for p, i in enumerate(o[:20], 1) if i in r), None),
         "top1 section": base_chunks[o[0]].split("\n", 1)[0]}
        for qq, r, o in zip(QUERIES, rel, order)]

    (RESULTS_DIR / "retrieval.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    write_report(results)
    charts(results)


def write_report(r):
    cols = ["Option", "chunks", "avg chunk chars", "Hit@1", "Hit@4", "MRR@10", "context tokens"]
    md = ["# Retrieval experiments\n",
          f"Test set: {len(QUESTIONS)} labelled questions (`experiments/testset.py`). "
          "Hit@k = the right section is in the top k results. MRR = 1/rank of the first right result, "
          "averaged (1.0 = always first). Context tokens = size of the top-4 chunks sent to the LLM.\n",
          "## 1. Chunking method\n", table(r["chunking"], cols),
          "\n## 2. Cleaning\n", table(r["cleaning"], cols),
          "\n## 3. Embedding model, keyword and hybrid search\n",
          table(r["models"], ["Option", "runs", "dims", "Hit@1", "Hit@4", "MRR@10", "ms per query"]),
          "\n## 4. Distance metric\n",
          f"Full 3072-dim vectors: cosine, dot and L2 give the same top-10 order: **{r['metric_same_order_3072']}**\n",
          table(r["metrics"], ["Option", "avg vector length", "Hit@1", "Hit@4", "MRR@10"]),
          "\n## 5. Top-k\n",
          f"{len(r['multi_chunk_questions'])} questions have their answer spread over 2+ chunks: "
          + "; ".join(r["multi_chunk_questions"]) + "\n",
          table(r["topk"], ["k", "Hit@k", "all parts found (multi-chunk questions)", "context tokens"]),
          "\n## 6. Embedding size\n",
          table(r["dims"], ["Option", "KB per vector", "index size (92 chunks)", "per 1M chunks", "Hit@1", "Hit@4", "MRR@10"]),
          f"\nLocal truncation vs asking the API for 768 dims: cosine = {r['truncation_vs_api_cosine']:.4f}; "
          f"the API's 768-dim vector has length {r['api768_length']:.3f} (not normalized).\n",
          "\n## 7. Best cosine score: on-topic vs off-topic questions\n",
          "\n".join(f"- {k}: {v:.3f}" for k, v in r["score_gap"].items() if k != "off-topic"),
          "\n" + "\n".join(f"- off-topic \"{k}\": {v:.3f}" for k, v in r["score_gap"]["off-topic"].items()),
          "\n## Per question (our final setup)\n",
          table([{"Question": p["question"], "first right result at rank": p["rank of first relevant"],
                  "top-1 chunk": p["top1 section"]} for p in r["per_question"]],
                ["Question", "first right result at rank", "top-1 chunk"])]
    (RESULTS_DIR / "retrieval.md").write_text("\n".join(md), encoding="utf-8")
    print("\nsaved experiments/results/retrieval.md")


def charts(r):
    # top-k curve
    fig, ax1 = plt.subplots(figsize=(7, 4))
    ks = [x["k"] for x in r["topk"]]
    ax1.plot(ks, [x["Hit@k"] * 100 for x in r["topk"]], marker="o", color="#2a6fdb", label="Hit@k (%)")
    ax1.plot(ks, [x["all parts found (multi-chunk questions)"] * 100 for x in r["topk"]], marker="s",
             color="#1a9e5c", label="all parts found (%)")
    ax1.legend(loc="lower right")
    ax1.set_xlabel("k (chunks returned)"); ax1.set_ylabel("questions with the answer in the top k (%)")
    ax1.set_ylim(0, 105); ax1.set_xticks(ks); ax1.axvline(4, color="gray", ls="--", lw=1)
    ax2 = ax1.twinx()
    ax2.bar(ks, [x["context tokens"] for x in r["topk"]], alpha=0.25, color="#e8833a", label="context tokens")
    ax2.set_ylabel("tokens sent to the LLM")
    ax1.set_zorder(ax2.get_zorder() + 1); ax1.patch.set_visible(False)
    ax1.set_title("Choosing k: accuracy vs prompt size (k=4 chosen)")
    fig.tight_layout(); fig.savefig(RESULTS_DIR / "topk.png", dpi=130); plt.close(fig)

    # chunking + models bars
    for key, fname, title in [("chunking", "chunking.png", "Chunking method"),
                              ("models", "models.png", "Embedding model / search type")]:
        rows = r[key]
        names = [x["Option"].replace("**", "") for x in rows]
        y = np.arange(len(rows))
        fig, ax = plt.subplots(figsize=(8, 0.45 * len(rows) + 1.2))
        ax.barh(y + 0.2, [x["Hit@1"] * 100 for x in rows], 0.4, label="Hit@1", color="#2a6fdb")
        ax.barh(y - 0.2, [x["Hit@4"] * 100 for x in rows], 0.4, label="Hit@4", color="#9cc0f5")
        ax.set_yticks(y, names); ax.invert_yaxis(); ax.set_xlim(0, 100)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06), ncol=2, frameon=False)
        ax.set_title(f"{title}: % of test questions answered")
        fig.tight_layout(); fig.savefig(RESULTS_DIR / fname, dpi=130); plt.close(fig)

    # dims
    rows = r["dims"]
    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.plot([x["dims"] for x in rows], [x["MRR@10"] for x in rows], marker="o")
    ax.set_xscale("log", base=2); ax.set_xlabel("dimensions (log scale)"); ax.set_ylabel("MRR@10")
    ax.set_title("Smaller vectors: storage vs quality"); ax.set_ylim(0, 1)
    fig.tight_layout(); fig.savefig(RESULTS_DIR / "dims.png", dpi=130); plt.close(fig)
    print("saved charts: topk.png, chunking.png, models.png, dims.png")


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    main()
