"""Bonus 1: which multimodal embedding finds the right screenshot? CLIP vs gemini-embedding-2.

    python experiments/run_images.py

For each labelled image question: is the right screenshot ranked first (Hit@1)?
For questions that need NO screenshot: how high is the best score anyway? The gap
between the two decides whether a threshold can separate "show a picture" from "don't".
"""
import json
import time

import numpy as np
from PIL import Image

from common import RESULTS_DIR, Cache, cosine_scores, table
from testset import IMAGE_QUESTIONS, OFF_TOPIC, QUESTIONS
from config import IMG_DIR

FILES = sorted(p for p in IMG_DIR.iterdir() if p.suffix == ".png")
# off-topic questions + docs questions that no screenshot answers (copyright, site_dir, docs_dir,
# stylesheet, JavaScript, strict). The dark-mode questions are NOT here: a screenshot fits them.
NO_IMAGE = OFF_TOPIC + [q for q, _ in QUESTIONS[4:7] + QUESTIONS[9:12]]


def clip_vectors():
    from sentence_transformers import SentenceTransformer
    model = SentenceTransformer("clip-ViT-B-32", device="cpu")
    images = model.encode([Image.open(p).convert("RGB") for p in FILES], normalize_embeddings=True)
    t = time.time()
    img_q = model.encode([q for q, _ in IMAGE_QUESTIONS], normalize_embeddings=True)
    ms = (time.time() - t) * 1000 / len(IMAGE_QUESTIONS)
    no_q = model.encode(NO_IMAGE, normalize_embeddings=True)
    return images, img_q, no_q, ms


def gemini2_vectors():
    from google import genai
    from google.genai import types
    client = genai.Client()
    cache = Cache("gemini-embedding-2__images")

    def embed(contents, keys):
        todo = [(c, k) for c, k in zip(contents, keys) if k not in cache.data]
        for c, k in todo:
            for attempt in range(6):
                try:
                    v = client.models.embed_content(model="gemini-embedding-2", contents=[c]).embeddings[0].values
                    break
                except Exception as e:
                    if "429" not in str(e) and "503" not in str(e):
                        raise
                    time.sleep(15 * (attempt + 1))
            cache.data[k] = np.array(v, dtype=np.float32)
            cache.save()
        return np.stack([cache.data[k] for k in keys])

    images = embed([types.Part.from_bytes(data=p.read_bytes(), mime_type="image/png") for p in FILES],
                   ["img:" + p.name for p in FILES])
    img_q = embed([q for q, _ in IMAGE_QUESTIONS], ["q:" + q for q, _ in IMAGE_QUESTIONS])
    no_q = embed(NO_IMAGE, ["q:" + q for q in NO_IMAGE])
    t = time.time()
    client.models.embed_content(model="gemini-embedding-2", contents=[f"latency probe {time.time()}"])
    return images, img_q, no_q, (time.time() - t) * 1000


def evaluate(name, images, img_q, no_q, ms):
    scores = cosine_scores(img_q, images)
    names = [p.name for p in FILES]
    hit1 = mrr = 0
    detail = []
    for (q, want), s in zip(IMAGE_QUESTIONS, scores):
        order = [names[i] for i in np.argsort(-s)]
        pos = order.index(want) + 1
        hit1 += pos == 1
        mrr += 1 / pos
        detail.append({"question": q, "expected": want, "rank": pos, "top1": order[0], "score": float(s.max())})
    right = np.array([s[names.index(w)] for (_, w), s in zip(IMAGE_QUESTIONS, scores)])
    no_best = cosine_scores(no_q, images).max(axis=1)
    n = len(IMAGE_QUESTIONS)
    row = {"Model": name, "Hit@1": hit1 / n, "MRR@10": mrr / n,
           "score of right image (mean)": float(right.mean()), "score of right image (min)": float(right.min()),
           "best score, no-image questions (max)": float(no_best.max()),
           "gap (min right - max no-image)": float(right.min() - no_best.max()),
           "ms per query": int(ms)}
    # best threshold: the one that classifies "attach / don't attach" most accurately
    cands = np.unique(np.concatenate([right, no_best]))
    acc = [((right >= t).sum() + (no_best < t).sum()) / (len(right) + len(no_best)) for t in cands]
    row["best threshold"] = float(cands[int(np.argmax(acc))])
    row["attach accuracy at best threshold"] = float(max(acc))
    print(f"  {name:22} Hit@1 {row['Hit@1']:.0%}  MRR {row['MRR@10']:.3f}  gap {row['gap (min right - max no-image)']:+.3f}"
          f"  best threshold {row['best threshold']:.3f} ({row['attach accuracy at best threshold']:.0%} correct)")
    return row, detail


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    print("Image retrieval: CLIP vs gemini-embedding-2")
    rows, details = [], {}
    for name, fn in [("CLIP ViT-B/32 (local)", clip_vectors), ("gemini-embedding-2 (API)", gemini2_vectors)]:
        row, detail = evaluate(name, *fn())
        rows.append(row)
        details[name] = detail
    cols = ["Model", "Hit@1", "MRR@10", "score of right image (mean)", "best score, no-image questions (max)",
            "gap (min right - max no-image)", "best threshold", "attach accuracy at best threshold", "ms per query"]
    md = ["# Image retrieval experiment (bonus 1)\n",
          f"{len(IMAGE_QUESTIONS)} questions with a labelled screenshot, {len(NO_IMAGE)} questions that need none.\n",
          table(rows, cols), ""]
    for name, detail in details.items():
        md += [f"\n## {name}\n", table(detail, ["question", "expected", "rank", "top1", "score"])]
    (RESULTS_DIR / "images.md").write_text("\n".join(md), encoding="utf-8")
    (RESULTS_DIR / "images.json").write_text(json.dumps({"rows": rows, "details": details}, indent=2), encoding="utf-8")
    print("saved experiments/results/images.md")
