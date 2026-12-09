# Design decisions: what we chose, what we compared it with, and why

Every choice in this project was **measured against its alternatives** on the same test.
This file gives, for each decision: the options, the numbers, the choice, and a short
answer to the question a reviewer is likely to ask.

All numbers come from scripts in `experiments/` (re-run them to reproduce):

| Script | Compares | Full results |
|---|---|---|
| `run_retrieval.py` | chunking, cleaning, embedding models, keyword/hybrid search, distance metric, k, vector size | [results/retrieval.md](experiments/results/retrieval.md) |
| `run_images.py` | CLIP vs gemini-embedding-2 for screenshots (bonus 1) | [results/images.md](experiments/results/images.md) |
| `run_vectordb.py` | Chroma's approximate search vs exact search | [results/vectordb.json](experiments/results/vectordb.json) |
| `run_agents.py` | chat models: does the agent call the right tools? | [results/agents.md](experiments/results/agents.md) |

---

## How we measured (read this first)

**The test set** ([experiments/testset.py](experiments/testset.py)): 36 MkDocs questions, each labelled with
the sentence in the docs that answers it ("evidence"). A returned chunk is *right* if it contains that sentence.
Judging by text, not by chunk ID, lets us score any chunking method the same way.
Most questions are **worded like a user**, not like the docs: *"Where does the generated HTML go?"*,
not *"site_dir"*. This tests search by meaning, not word matching.

**The scores:**

| Metric | Meaning | Example |
|---|---|---|
| **Hit@1** | % of questions where the **first** result is right | 94% = 34 of 36 |
| **Hit@4** | % where a right result is somewhere in the **top 4** (what the LLM sees) | 100% |
| **MRR** | average of 1/(position of the first right result); 1.0 = always first | right result 2nd → 0.5 |
| **Context tokens** | size of the top-4 chunks we paste into the prompt | ~1000 tokens |

**One rule for reading the tables:** with 36 questions, **one question = 2.8%**. A difference of 1 question
(94% vs 92%) is a tie: it could be luck. A difference of 4–5 questions (94% vs 81%) is real.

**Fair comparison:** each experiment changes **one** thing and keeps everything else at our final setup
(heading chunks, max 2000 characters, cleaned, gemini-embedding-001 with task types, cosine, k = 4).

---

## 1. Chunking method → headings (structure-aware)

![chunking](experiments/results/chunking.png)

| Option | Hit@1 | Hit@4 | MRR | prompt tokens |
|---|---|---|---|---|
| Whole page (1 chunk per page) | 67% | 94% | 0.768 | **13,241** |
| Fixed size 500 characters | 28% | 75% | 0.470 | 495 |
| Fixed size 1000 characters | 39% | 83% | 0.604 | 961 |
| Recursive splitter 1000 (LangChain) | 31% | 86% | 0.569 | 871 |
| **Headings + heading path, max 2000 (ours)** | **94%** | **100%** | **0.972** | 1,046 |

**Why headings win by so much (94% vs ~30–40%):** the MkDocs guide is written as *one topic per heading*.
Every `mkdocs.yml` option (`site_name`, `nav`, `copyright`...) has its own heading. Cutting at headings gives
one chunk = one topic, so its vector means one clear thing. Fixed-size and recursive splitters ignore the
structure: they cut a topic in half, or glue the end of one option to the start of the next. The vector
becomes a blur of two topics and matches neither well.

**Why not whole pages?** Hit@4 = 94% looks good, but it's misleading. There are only 9 pages, so the
top 4 is almost half of all the docs. It costs **13× more tokens** per question. And the embedding
model only reads the first 2048 tokens of each input, so most of the long configuration page is never
embedded at all.

> **If asked "Why not fixed-size chunks? They are the default in many tutorials."**
> We measured it: 39% vs 94% right on the first try. Fixed-size chunks cut sections in the middle.
> Our docs already have headings that mark where each topic starts and ends, so we use them.

## 2. Chunk size → max 2000 characters

| Max size | chunks | Hit@1 | MRR | prompt tokens |
|---|---|---|---|---|
| 1000 | 140 | 81% | 0.903 | 720 |
| **2000 (ours)** | 92 | **94%** | 0.972 | 1,046 |
| 4000 | 78 | 97% | 0.986 | 1,307 |

Most sections are short anyway; the limit only splits the few long ones (e.g. `nav`, `Configuration Inheritance`).
**1000 is clearly worse** (−5 questions): it splits sections that belong together, like an option and its YAML
example. **4000 vs 2000 is a tie** (1 question) but sends **25% more tokens** with every question.
2000 characters (~500 tokens) is also far below the embedding model's 2048-token input limit.

**Overlap** (repeat the last paragraph of a split section in the next piece): no difference on this test
(both 94%), because only a few sections are long enough to be split. We keep it because it costs little
(+6% tokens) and protects a sentence that falls on the border of a split.

> **If asked "Why 2000 and not bigger?"** 4000 was only 1 question better (a tie) but makes every prompt 25% bigger.
> 1000 was clearly worse because it cut sections in half.

## 3. Heading path and tiny-chunk merge → both kept (small effect, stated honestly)

| Option | Hit@1 | MRR |
|---|---|---|
| Headings **without** the path `[Configuration > Project information > copyright]` | 92% | 0.958 |
| Tiny page intros kept as their own chunks | 92% | 0.958 |
| **Ours (path + intros merged)** | **94%** | **0.972** |

- **Heading path:** +1 question (a tie). We keep it mostly for the **LLM, not the search**: a chunk that only says
  *"Set the copyright information..."* tells the LLM nothing about where it comes from. The path lets it
  understand and **cite** the section.
- **Merging tiny page intros:** found by reading the per-question results. *"How do I install MkDocs?"* returned
  the 39-character intro *"MkDocs Installation: A guide to installing MkDocs"* first, instead of the section
  that holds the `pip install` command. Small intros look very similar to many questions but hold no answer,
  so we glue an intro shorter than 100 characters to the next section.

## 4. Cleaning → clean prose, keep code

| Option | chunks | Hit@1 | MRR | prompt tokens |
|---|---|---|---|---|
| Raw Markdown | 96 | 92% | 0.958 | 1,101 |
| **Cleaned (ours)** | 92 | **94%** | **0.972** | **1,046** |

**Honest result:** for *search*, cleaning gives about the same result (+1 question, a tie). Modern embedding models
mostly ignore markup. Cleaning still pays off in three ways:
1. **Smaller prompts:** 5% fewer tokens (link URLs, HTML and anchors are gone).
2. **Cleaner context for the LLM:** it reads `docs_dir` instead of `[docs_dir](configuration.md#docs_dir)`.
3. **Fewer junk chunks:** `cli.md` holds only a build directive (`::: mkdocs-click`) and no text; cleaned, it disappears.

We **keep code blocks untouched**: they are often the answer itself (the YAML to write in `mkdocs.yml`).

> **If asked "Did cleaning improve retrieval?"** Barely: 1 question, which is a tie. Its value is a smaller, cleaner
> prompt and no junk chunks. We tested it instead of assuming it helps.

## 5. Embedding model → gemini-embedding-001 with task types

![models](experiments/results/models.png)

| Option | runs | Hit@1 | Hit@4 | MRR | ms per question |
|---|---|---|---|---|---|
| **gemini-embedding-001 + task types (ours)** | API | **94%** | **100%** | **0.972** | ~1000 |
| gemini-embedding-001, **no** task types | API | 81% | 100% | 0.903 | ~900 |
| gemini-embedding-2 + task types | API | 83% | 100% | 0.912 | ~1000 |
| bge-base-en-v1.5 | local CPU | 78% | 97% | 0.880 | 60 |
| bge-small-en-v1.5 | local CPU | 81% | 97% | 0.881 | 32 |
| all-MiniLM-L6-v2 | local CPU | 69% | 92% | 0.784 | 32 |

- **Gemini-001 is the most accurate:** +5 questions over the best local model. It's free with an AI Studio key.
- **Task types matter a lot (94% vs 81%):** chunks are embedded as `RETRIEVAL_DOCUMENT`, questions as `RETRIEVAL_QUERY`.
  A question ("how do I...?") and the paragraph that answers it are written very differently. The task types are
  trained to bring them together. It's one setting, and it's worth 5 questions.
- **gemini-embedding-2** is newer and multimodal, but worse here on text-only search. We use it for images (decision 10).
- **The trade-off with local models:** they are ~30× faster (no network) and have **no quota**. If we needed offline
  use or millions of questions per day, `bge-small` (81%) would be the choice.
- *The lab's `nomic-embed-text` could not be tested: its custom model code doesn't run with the current
  `transformers` library (it needs Ollama, which this project doesn't use). `bge-base` is a model of the same size.*

> **If asked "Why pay the network delay for Gemini?"** It found the right section first for 34 of 36 questions,
> vs 29 for the best local model. One second of embedding is small next to the LLM's own answer time.

## 6. Keyword search and hybrid search → not used (and why)

| Option | Hit@1 | Hit@4 | MRR |
|---|---|---|---|
| BM25 keyword search | 50% | 69% | 0.590 |
| Hybrid: Gemini + BM25 (Reciprocal Rank Fusion) | 67% | 92% | 0.783 |
| **Gemini only (ours)** | **94%** | **100%** | **0.972** |

BM25 finds chunks that share **words** with the question. Our users ask in **their own words**
("where does the HTML go?") and the docs use other words ("site_dir: the directory where the output HTML...").
Keyword search misses those, and mixing it in (hybrid) **pulls good dense results down**.

*Limit of this test:* our questions were written to avoid the docs' wording on purpose. For questions that name
an exact option ("what does `use_directory_urls` do?"), BM25 is strong. Hybrid search would be worth re-testing
with a set of exact-name questions.

## 7. Distance metric → cosine

| Vectors | cosine | dot product | L2 (Euclidean) | L1 (Manhattan) |
|---|---|---|---|---|
| Full 3072 dims (length = 1.000) | 94% | 94% | 94% | 89% |
| Shortened to 256 dims (length = 0.39) | 86% | **42%** | 86% | 86% |

*(Hit@1)*

- With the **full Gemini vectors** (all normalized to length 1), cosine, dot product and L2 return the **exact same
  top-10 order** for every question (checked by the script). This is the math from lab section 13:
  for length-1 vectors, dot = cosine and L2² = 2 − 2·cosine.
- With **shortened** vectors (not length 1), **dot product collapses from 86% to 42%**: it now rewards vectors
  that are simply longer, not more similar. Cosine divides the length out, so it's safe in both cases.
- Chroma's default is **L2**; we set `hnsw:space = cosine` explicitly.

> **If asked "Why cosine and not dot product, which is faster?"** On our full vectors they give identical results.
> But cosine stays correct if the vectors are not normalized, and we showed dot product drops to 42% in that case.
> Correct in every case beats a tiny speed gain.

## 8. Number of results (k) → 4

![top-k](experiments/results/topk.png)

| k | Hit@k | both parts found (answers spread over 2 chunks) | prompt tokens |
|---|---|---|---|
| 1 | 94% | 0% | 277 |
| 2 | 100% | 33% | 543 |
| 3 | 100% | 100% | 794 |
| **4** | **100%** | **100%** | **1,046** |
| 10 | 100% | 100% | 2,597 |

- **k = 1 is not enough:** 2 questions have their right answer at position 2.
- Some answers are **spread over two chunks** (e.g. "add a page to the navigation" is in both the `nav` option
  and the "Configure Pages and Navigation" section). k = 2 finds both parts only 33% of the time; **k = 3 is the
  smallest k that gets everything**.
- **We use k = 4:** one chunk of safety margin, because only 3 test questions needed two chunks, and real
  questions can be broader. It costs ~250 tokens (~25%), a tiny part of Gemini's context window.
  Going higher (k = 10) adds 2.5× the tokens and only **more noise** for the LLM to read.

> **If asked "Why not k = 10 to be safe?"** Accuracy is already 100% at k = 3. More chunks only add unrelated text,
> which can distract the LLM, and cost more tokens.

## 9. Vector size and the vector database → 3072 dims, Chroma

### Vector size (optimization)
Gemini embeddings are trained so the **first numbers carry the most meaning** ("Matryoshka" training), so a vector
can be shortened to save space. Shortening it ourselves gives exactly what the API returns when asked for fewer
dimensions (cosine 1.0000 between the two).

![dims](experiments/results/dims.png)

| Dimensions | index size (our 92 chunks) | per 1 million chunks | Hit@1 | MRR |
|---|---|---|---|---|
| **3072 (ours)** | 1.1 MB | 12 GB | **94%** | **0.972** |
| 768 | 276 KB | 3 GB | 92% | 0.958 |
| 256 | 92 KB | 1 GB | 86% | 0.924 |
| 128 | 46 KB | 0.5 GB | 81% | 0.891 |

**Decision: full 3072.** 768 is 4× smaller and lost just 1 question at rank 1 (a tie), and none in the top 4.
For our 92 chunks, though, the whole index is only 1.1 MB, so there's nothing to save.
**At a million chunks we would pick 768** (3 GB instead of 12 GB for almost the same quality). Below 256 the loss becomes real.

### Vector database
| Option | Keeps data after restart | Metadata (source, URL) | Needs a server | Notes |
|---|---|---|---|---|
| InMemoryVectorStore (the lab) | ✗ re-embeds every run | ✓ | ✗ | re-embedding costs API quota every run |
| FAISS | only by saving the index file yourself | ✗ (you store it yourself) | ✗ | fastest at millions of vectors |
| pgvector (PostgreSQL) | ✓ | ✓ (SQL) | **✓** | best when you already run Postgres |
| **Chroma (ours)** | **✓ (a folder)** | **✓** | **✗** | collections, cosine setting, `pip install` only |

Search quality doesn't depend on the database: the same vectors give the same neighbours. We checked that
Chroma's fast approximate index (HNSW) returns **exactly the same top 4 as an exact search** (100% overlap).
At 92 vectors, exact search is even faster (0.06 ms vs 0.37 ms per question). HNSW only pays off at
hundreds of thousands of vectors.

**Why persistence matters here:** the free tier allows about **1,000 embedding requests per day** for
gemini-embedding-001, and every text counts as one request. We hit this limit while running the experiments.
The lab's in-memory store would re-embed the 92 chunks on every start. Chroma embeds them **once**.

## 10. Screenshots (bonus 1) → gemini-embedding-2, not CLIP

| Model | right screenshot first | MRR | "attach a picture or not" decided correctly | ms per question |
|---|---|---|---|---|
| CLIP ViT-B/32 (local) | 50% | 0.692 | 90% (threshold 0.27) | 7 |
| **gemini-embedding-2 (API)** | **90%** | **0.950** | **95% (threshold 0.42)** | ~370 |

10 questions labelled with the right screenshot, plus 11 questions that need no screenshot
([results/images.md](experiments/results/images.md)).

- **CLIP was our first choice** (the assignment suggests it). It works on photos but is weak on **screenshots of
  web pages**: it learned from internet photos with captions, and it reads text inside images poorly.
  Its scores bunch together (0.27–0.36), so the right screenshot and a wrong one look alike.
- **gemini-embedding-2** is a newer multimodal model (text and images in one vector space) that understands
  UI screenshots much better: **9 of 10 right**.
- **Threshold:** a screenshot is attached only if its similarity reaches **0.42**. The script tried every possible
  threshold and kept the one that best separates "a screenshot helps" from "no screenshot needed".
- **The threshold is not perfect, and the samples show it.** Right screenshots score 0.43–0.52, but a question
  that needs no screenshot can reach 0.44–0.45: the two groups **overlap**. In the sample run,
  `readthedocs.png` was attached to "deploy to GitHub Pages" (0.443) and to "add a shopping cart" (0.452).
  Raising the threshold to 0.46 removes those two but also loses 3 of the 10 right screenshots, so 0.42 stays.
  Ways to improve it: a threshold per image, require a clear margin between the 1st and 2nd image, or let the
  LLM see the screenshot's caption and decide if it's relevant.
- CLIP is still in the code (`IMAGE_EMBEDDER=clip` in `.env`) to show the comparison live.
- *Link to the course:* this is pattern recognition. Each image becomes a feature vector, and a query is matched
  by nearest neighbour with a distance metric. The difference from classic features (color histograms, edges)
  is that the features are learned by a neural network.

## 11. Chat model → gemini-3.5-flash-lite

The chat model is the agent's "brain": it decides **which tool to call, with which arguments**, and writes the answer.
So we tested exactly that: 12 questions, each labelled with the tools it needs (4 docs only, 3 time only,
2 both, 3 none). A run is right when the agent calls **exactly** that set of tools.
Candidates: the models this API key can use (`gemini-2.5-flash` is no longer offered to new accounts).

| Model | right tools (of 12) | avg seconds per question | Free-tier note |
|---|---|---|---|
| gemini-3.5-flash | **12** | 39.2 | slow: frequent per-minute limits and waits |
| **gemini-3.5-flash-lite (ours)** | **12** | **2.8** | fast, no waiting |
| gemini-3.1-flash-lite | 10 | 16.2 | older generation |
| gemini-3.8-flash | not measurable | — | only **20 requests per day** free; one agent question needs 2–3 calls |

Full table with every tool call and its arguments: [results/agents.md](experiments/results/agents.md).

**The two mistakes of gemini-3.1-flash-lite** show *why* tool choice matters:
- *"Give me the `copyright` line for my mkdocs.yml with the current year"*: it called only `get_time` and wrote the
  line **from memory** without checking the docs. The answer happened to be right, but nothing grounded it.
- *"How do I add a shopping cart to my MkDocs site?"* (not in the docs): it answered without searching.
  The 3.5 models **searched first**, found nothing about carts, and said the docs don't cover it. That is the honest answer.

**Decision: gemini-3.5-flash-lite.** It ties the bigger 3.5-flash on correctness (12/12) and is **14× faster**.
For a chat app, waiting 39 s per question is not acceptable, and a "lite" model is enough here because the hard
part (finding the right text) is done by retrieval, not by the model's own knowledge.

**Temperature:** left at the model default (1.0), as Google recommends for Gemini 3 models. Lower values can make
them repeat themselves or loop.

> **If asked "Why not the biggest/newest model?"** We measured it: 3.5-flash made the same tool choices, only
> 14× slower, and 3.8-flash's free tier (20 requests/day) can't even run our 12-question test. In RAG, the
> model mainly has to pick the tool and summarise retrieved text, so a smaller model is enough.
>
> **If asked "How do you know the agent picks the right tools?"** We labelled 12 questions with the tools
> they need and checked the actual calls, including "both tools" and "no tool" cases. See results/agents.md.
>
> **If asked "Is 12 questions enough?"** It's small (one question = 8%), so we only claim that both 3.5 models
> got every case right and that 3.1-flash-lite made two real mistakes. The speed difference (2.8 s vs 39 s)
> is large enough to be clear.

---

## Limits of these experiments (say them before you're asked)

- **Small test set (36 questions):** 1 question = 2.8%, so we only trust differences of 3+ questions.
- **We wrote the questions and labels ourselves.** We avoided the docs' wording on purpose, which favours
  meaning-based search over keyword search (see decision 6).
- **Mostly one answer per question:** only 3 questions need two chunks, which is why we keep a margin on k.
- **Free-tier limits** shaped some choices: persistence and caching (decision 9), one text per request
  for gemini-embedding-2, and the chat model (gemini-3.8-flash allows only 20 requests per day).
- **The agent test ran each question once.** At temperature 1.0, answers vary a little between runs; a second
  run could flip a borderline case. Speeds depend on Google's load at that moment.
