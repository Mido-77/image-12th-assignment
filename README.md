# MkDocs Guide Agent: Agentic RAG with LangGraph + Gemini

Practice assignment of the *Agents & RAG* lab (Image Processing & Pattern Recognition, section 12).

An agent that helps people use [MkDocs](https://github.com/mkdocs/mkdocs). It has two tools:

- **`search_mkdocs_docs(query)`**: RAG over the MkDocs user guides (`docs/user-guide/*.md`), plus the most relevant screenshot from `docs/img/` (bonus 1, CLIP).
- **`get_time(timezone)`**: the current date and time.

Bonus 2: a Streamlit chat app (`app.py`).

> New to the project? [`STUDY_GUIDE.md`](STUDY_GUIDE.md) explains every step in simple words.

## Architecture

```mermaid
flowchart LR
  subgraph offline["Offline: python build_index.py"]
    MD["9 user-guide pages (.md)"] --> CL["clean + chunk by heading<br/>(chunking.py)"] --> GE["Gemini embeddings<br/>gemini-embedding-001"] --> CT[("Chroma: mkdocs_text<br/>cosine")]
    IMG["10 screenshots (.png)"] --> CI["CLIP image encoder<br/>clip-ViT-B-32"] --> CIM[("Chroma: mkdocs_images<br/>cosine")]
  end
  subgraph online["Online: each question"]
    U((user)) --> A["agent (Gemini Flash)"]
    A -- tool call --> T1["search_mkdocs_docs"] --> CT & CIM
    A -- tool call --> T2["get_time"]
    T1 & T2 -- result --> A --> ANS((answer))
  end
```

| Part | Runs where |
|---|---|
| Gemini chat model and Gemini text embeddings | Google's servers, through the free [Google AI Studio](https://aistudio.google.com/apikey) API key (not Google Cloud / Vertex AI) |
| Chroma vector DB, CLIP, the LangGraph agent loop, Streamlit | Locally, on a normal laptop CPU. No GPU or Colab needed |

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

copy .env.example .env            # macOS/Linux: cp .env.example .env
# then paste your Google AI Studio key into .env (GOOGLE_API_KEY=...)

python chunking.py                # optional: look at the chunks
python build_index.py             # embed text (Gemini) + screenshots (CLIP) into ./chroma_db
python agent.py "How do I add a page to the navigation?"   # one question in the terminal
python run_samples.py             # writes the graph, retrieval samples and traces to outputs/
streamlit run app.py              # chat app on http://localhost:8501
```

## Files

| File | What it does |
|---|---|
| `config.py` | Paths, model names, chunk size, top-k, thresholds |
| `chunking.py` | Load → clean → chunk the Markdown pages (deliverables 1 and 2) |
| `retrieval.py` | Embedding models, Chroma collections, text and image search |
| `build_index.py` | Embeds everything and stores it in Chroma (deliverables 3 and 4) |
| `agent.py` | The two tools and the LangGraph agent (deliverable 6) |
| `run_samples.py` | Runs the sample questions, saves retrieval samples and traces (deliverables 5 and 7) |
| `app.py` | Streamlit chat app (bonus 2) |
| `data/mkdocs/` | Snapshot of `docs/user-guide` and `docs/img` from the MkDocs repo (BSD-2 license, see `data/mkdocs/LICENSE`) |
| `outputs/` | Generated: graph picture, retrieval samples, agent traces |

---

## 1. Chunking method

**Heading-based (structure-aware) chunking, with a size limit and overlap for long sections.**

1. Each page is split at its Markdown headings (`#` to `####`). The MkDocs guides are written as one topic per heading; in `configuration.md` every option (`site_name`, `nav`, `copyright`, ...) has its own `###` heading. So **one chunk = one topic**, and its embedding is about one thing instead of a blurry mix of a whole page.
2. Every chunk starts with its **heading path**, e.g. `[Configuration > Project information > copyright]`. A section read alone loses its context ("Set the copyright information..."); the path brings it back, and it is embedded too, so a question that names the option matches it.
3. Sections longer than **2000 characters** are split again at paragraph breaks, and the last paragraph is repeated at the start of the next piece (**overlap**), so an idea on the border is not lost. 2000 characters (about 500 tokens) fit easily in the embedding model's 2048-token limit, and 4 of them make a compact prompt.
4. **Code blocks are never split**, and `#` lines inside code blocks (YAML comments) are not taken as headings.
5. Headings with no text of their own (e.g. `## Project information`, which only holds `###` children) don't become empty chunks.

Each chunk keeps metadata: source file, heading path, part number (`1/2`) and a link to the real page on mkdocs.org (e.g. `https://www.mkdocs.org/user-guide/configuration/#copyright`), so the agent can cite its source.

**Result:** 9 pages → **96 chunks**, average 966 characters (min 39, max 2023). Run `python chunking.py` to list them.

*Not chosen:* fixed-size chunks (every N characters) cut sentences and YAML examples in half, and sentence-level chunks are too small to answer "how do I..." questions.

## 2. Chunk cleaning

Prose is cleaned; **code blocks and inline code are kept exactly as they are**, because they often *are* the answer (the YAML to put in `mkdocs.yml`).

| What | Example | Why |
|---|---|---|
| Link URLs removed, link text kept | `[docs_dir](configuration.md#docs_dir)` → `docs_dir` | URLs are noise for the meaning; the reader only sees the text |
| Reference-link definitions removed | `[Getting Started]: ../getting-started.md` | Addresses only, no meaning |
| HTML tags removed | `<div class="carousel-item">` | Page layout, not content |
| Images → their alt text | `![Add Python to PATH](../img/win-py-install.png)` → `(screenshot: Add Python to PATH)` | The words still help the search; the picture itself is indexed with CLIP |
| Callout markers normalized | `> NOTE:` → `Note:`, `!!! note "Title"` → `Note: Title` | The symbols are markup, but the word "Note"/"Warning" carries meaning |
| Attribute lists removed | `**locale**{ #mkdocs-locale }` → `locale` | Only used to build HTML anchors |
| Bold markers, `---` rules, blockquote `>`, extra blank lines | `**default**: null` → `default: null` | Formatting only |
| Build-time directives removed | `::: mkdocs-click` (all of `cli.md`) | A placeholder that MkDocs fills in when it builds the site; no text to search |

## 3. Embedding model

**Text: Google `gemini-embedding-001`** (3072 dimensions), through the free Gemini API key from Google AI Studio.

- Strong retrieval quality on English technical text, accepts inputs up to 2048 tokens, and is free.
- **Asymmetric task types:** chunks are embedded with `RETRIEVAL_DOCUMENT` and questions with `RETRIEVAL_QUERY` (LangChain's `embed_documents` / `embed_query` set them). A question and the paragraph that answers it are worded differently; these task types are trained to bring them together.

**Images (bonus 1): CLIP `clip-ViT-B-32`** (512 dimensions, via `sentence-transformers`, runs locally on the CPU). CLIP maps images and text into **one shared vector space**, so a text question can be compared directly with a screenshot.

## 4. Vector DB and distance metric

**Chroma** (persistent, saved to `./chroma_db`), with **cosine distance**: `collection_metadata={"hnsw:space": "cosine"}`.

- Persistent: the documents are embedded **once** (`build_index.py`) instead of on every run, which saves time and free-tier quota. Unlike pgvector, it needs no server; it's a Python package.
- **Cosine** because for text embeddings only the *direction* of the vector (the meaning) matters, not its length. Chroma's default is `l2`, so we set cosine explicitly. Chroma returns a cosine *distance* (`1 − similarity`); the code converts it back to similarity for the reports. (Gemini's full 3072-dimension vectors are normalized, so cosine, dot product and L2 would give the same ranking here. Cosine stays correct even if the vectors are not normalized.)
- Search index: HNSW (approximate nearest neighbours), Chroma's built-in index.
- **Two collections:** `mkdocs_text` (Gemini, 96 vectors) and `mkdocs_images` (CLIP, 10 vectors). Vectors from different models live in different spaces and cannot be compared, so they are never mixed.
- **Top-k = 4** text chunks per search. For images, only the best screenshot, and only if its CLIP similarity is **≥ 0.31**. CLIP's text-to-screenshot scores bunch between 0.21 and 0.35 (CLIP learned from photos, not UI screenshots), so a lower threshold attached unrelated screenshots in our tests.

## 5. Sample questions and retrieved context

RESULTS_5

## 6. The agent

A LangGraph `StateGraph` over `MessagesState` (`agent.py`):

![Agent graph](outputs/agent_graph.png)

- **`agent` node**: Gemini (`gemini-2.5-flash`, temperature 0) with both tools bound (`bind_tools`) and a system prompt that says when to use each tool.
- **`tools_condition`**: if the model's reply contains a tool call, go to `tools`; otherwise end.
- **`tools` node** (`ToolNode`): runs the Python function and returns its result as a `ToolMessage`, then goes **back to the agent**. This loop lets the agent use several tools before it answers.
- **Checkpointer** (`InMemorySaver`): short-term memory per `thread_id`, used by the Streamlit app for follow-up questions.
- `search_mkdocs_docs` uses `response_format="content_and_artifact"`: the LLM reads the text context, and the screenshot paths ride along as an *artifact* that only the app uses.
- `get_time` uses IANA time-zone names (`zoneinfo` + `tzdata`) and returns a clear error for an invalid zone instead of crashing.

## 7. Agent traces

RESULTS_7

## Bonus

1. **Multimodal embeddings:** CLIP image vectors for the screenshots in `docs/img/` (the SVG diagram is skipped: CLIP needs pixels). The search tool attaches the best-matching screenshot, and the app shows it.
2. **Running application:** `streamlit run app.py`. A chat with example buttons, the tool calls (name, arguments, result) in fold-out boxes, the screenshots, and the answers. A "New conversation" button resets the thread.

RESULTS_BONUS
