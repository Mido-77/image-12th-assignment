# MkDocs Guide Agent: Agentic RAG with LangGraph + Gemini

| Student Name | ID |
|---|---|
| **Mohamed Tarek Essam** | **232004026** |

Practice assignment of the *Agents & RAG* lab (Image Processing & Pattern Recognition, section 12).

An agent that helps people use [MkDocs](https://github.com/mkdocs/mkdocs). It has two tools:

- **`search_mkdocs_docs(query)`**: RAG over the MkDocs user guides (`docs/user-guide/*.md`), plus the most relevant screenshot from `docs/img/` (bonus 1, multimodal embeddings).
- **`get_time(timezone)`**: the current date and time.

Bonus 2: a Streamlit chat app (`app.py`).

| Document | For |
|---|---|
| **This README** | Deliverables 1–7 |
| [**DESIGN_DECISIONS.md**](DESIGN_DECISIONS.md) | Every choice **measured against its alternatives** (chunking, cleaning, embedding model, hybrid search, distance metric, k, vector size, vector DB, image model, chat model) |
| [**STUDY_GUIDE.md**](STUDY_GUIDE.md) | Every step explained in simple words |

## Architecture

```mermaid
flowchart LR
  subgraph offline["Offline, once: python build_index.py"]
    MD["9 user-guide pages (.md)"] --> CL["clean + chunk by heading<br/>(chunking.py)"] --> GE["gemini-embedding-001<br/>3072 dims"] --> CT[("Chroma: mkdocs_text<br/>cosine")]
    IMG["10 screenshots (.png)"] --> CI["gemini-embedding-2<br/>(multimodal)"] --> CIM[("Chroma: mkdocs_images_gemini<br/>cosine")]
  end
  subgraph online["Online: each question"]
    U((user)) --> A["agent (gemini-3.5-flash-lite)"]
    A -- tool call --> T1["search_mkdocs_docs"] --> CT & CIM
    A -- tool call --> T2["get_time"]
    T1 & T2 -- result --> A --> ANS((answer))
  end
```

| Part | Runs where |
|---|---|
| Gemini chat model and Gemini embeddings | Google's servers, through the free [Google AI Studio](https://aistudio.google.com/apikey) API key (not Google Cloud / Vertex AI) |
| Chroma vector DB, the LangGraph agent loop, Streamlit (and CLIP, if selected) | Locally, on a normal laptop CPU. No GPU or Colab needed |

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

copy .env.example .env            # macOS/Linux: cp .env.example .env
# then paste your Google AI Studio key into .env (GOOGLE_API_KEY=...)

python chunking.py                # optional: look at the chunks
python build_index.py             # embed text + screenshots into ./chroma_db (once)
python agent.py "How do I add a page to the navigation?"   # one question in the terminal
python run_samples.py             # writes the graph, retrieval samples and traces to outputs/
streamlit run app.py              # chat app on http://localhost:8501
```

Experiments (optional, they use the free daily quota, ~1000 embedding requests per model per day):

```bash
python experiments/run_retrieval.py   # chunking, cleaning, models, hybrid, metric, k, dims
python experiments/run_images.py      # CLIP vs gemini-embedding-2
python experiments/run_vectordb.py    # Chroma HNSW vs exact search
python experiments/run_agents.py      # chat models: right tools?
```

## Files

| File | What it does |
|---|---|
| `config.py` | Paths, model names, chunk sizes, top-k, thresholds |
| `chunking.py` | Load → clean → chunk the Markdown pages (deliverables 1 and 2) |
| `retrieval.py` | Embedding models, Chroma collections, text and image search |
| `build_index.py` | Embeds everything and stores it in Chroma (deliverables 3 and 4) |
| `agent.py` | The two tools and the LangGraph agent (deliverable 6) |
| `run_samples.py` | Runs the sample questions, saves retrieval samples and traces (deliverables 5 and 7) |
| `app.py` | Streamlit chat app (bonus 2) |
| `experiments/` | Labelled test set and the comparison scripts; results in `experiments/results/` |
| `data/mkdocs/` | Snapshot of `docs/user-guide` and `docs/img` from the MkDocs repo (BSD-2 license, see `data/mkdocs/LICENSE`) |
| `outputs/` | Generated: graph picture, retrieval samples, agent traces, app screenshots |

---

## 1. Chunking method

**Heading-based (structure-aware) chunking**, with a size limit for long sections.

1. Each page is split at its Markdown headings (`#` to `####`). The MkDocs guide is written as one topic per heading
   (in `configuration.md` every option has its own `###`), so **one chunk = one topic**.
2. Every chunk starts with its **heading path**, e.g. `[Configuration > Project information > copyright]`, so it
   makes sense on its own and the agent can cite it.
3. A section longer than **2000 characters** is split again at paragraph breaks, and the last paragraph is
   repeated in the next piece (overlap).
4. **Code blocks are never split**, and `#` lines inside code blocks (YAML comments) are not taken as headings.
5. A **page intro shorter than 100 characters** is merged into the next section (alone, it won searches without holding any answer).

Metadata per chunk: source file, heading path, part number, and a link to the page on mkdocs.org.
**Result:** 9 pages → **92 chunks**, average ~1000 characters.

**Measured** (36 labelled questions, [DESIGN_DECISIONS.md §1–3](DESIGN_DECISIONS.md#1-chunking-method--headings-structure-aware)):
right section first for **94%** of questions vs 28–39% for fixed-size and recursive splitters. Whole pages need 13× more tokens.
Max size 1000 was clearly worse (81%), and 4000 was a tie that costs 25% more tokens.

## 2. Chunk cleaning

Prose is cleaned; **code blocks and inline code are kept as they are**, because they are often the answer (the YAML for `mkdocs.yml`).

| What | Example | Why |
|---|---|---|
| Link URLs removed, link text kept | `[docs_dir](configuration.md#docs_dir)` → `docs_dir` | URLs are noise; the reader sees only the text |
| Reference-link definitions removed | `[Getting Started]: ../getting-started.md` | Addresses, no meaning |
| HTML tags removed | `<div class="carousel-item">` | Page layout, not content |
| Images → their alt text | `![Add Python to PATH](../img/...)` → `(screenshot: Add Python to PATH)` | The words help the search; the picture is embedded separately |
| Callout markers normalized | `> NOTE:` → `Note:`, `!!! note "Title"` → `Note: Title` | The symbols are markup; the word "Note"/"Warning" carries meaning |
| Attribute lists removed | `**locale**{ #mkdocs-locale }` → `locale` | Only used for HTML anchors |
| Bold markers, `---` rules, `>` quote markers, extra blank lines | `**default**: null` → `default: null` | Formatting only |
| Build-time directives removed | `::: mkdocs-click` (all of `cli.md`) | Filled in only when the site is built; no text |

**Measured** ([§4](DESIGN_DECISIONS.md#4-cleaning--clean-prose-keep-code)): retrieval was about the same as raw Markdown
(+1 question, a tie). Its real gains are 5% smaller prompts, cleaner text for the LLM, and no empty junk chunks.

## 3. Embedding model

**Text: `gemini-embedding-001`** (3072 dimensions, free AI Studio key), with **task types**:
chunks are embedded as `RETRIEVAL_DOCUMENT` and questions as `RETRIEVAL_QUERY`.

**Images (bonus 1): `gemini-embedding-2`**, a multimodal model that puts text and images in one vector space.

**Measured** ([§5](DESIGN_DECISIONS.md#5-embedding-model--gemini-embedding-001-with-task-types), [§10](DESIGN_DECISIONS.md#10-screenshots-bonus-1--gemini-embedding-2-not-clip)):

| Text model | Hit@1 | | Image model | right screenshot first |
|---|---|---|---|---|
| **gemini-embedding-001 + task types** | **94%** | | **gemini-embedding-2** | **90%** |
| same, without task types | 81% | | CLIP ViT-B/32 (local) | 50% |
| gemini-embedding-2 | 83% | | | |
| bge-small-en-v1.5 (best local) | 81% | | | |
| BM25 keyword / hybrid | 50% / 67% | | | |

## 4. Vector DB and distance metric

**Chroma** (saved to `./chroma_db`, no server), **cosine distance** (`hnsw:space = cosine`; Chroma's default is L2).
Two collections, because vectors from different models can't be compared: `mkdocs_text` (92 vectors) and
`mkdocs_images_gemini` (10 vectors). Top **k = 4** text chunks; the best screenshot is attached only if its similarity is ≥ 0.42.

**Measured** ([§7–9](DESIGN_DECISIONS.md#7-distance-metric--cosine)):
- On the full (length-1) Gemini vectors, cosine, dot product and L2 give the **same order**. On shortened vectors,
  dot product drops from 86% to **42%** while cosine stays at 86%, so cosine is the safe choice.
- **k:** k = 3 is the smallest k that finds every part of answers spread over two chunks; k = 4 adds one chunk of margin (~250 tokens).
- **Chroma's HNSW** index returned exactly the same top 4 as exact search. We picked Chroma for **persistence**:
  the free tier allows ~1000 embedding requests per day, so the chunks are embedded once, not on every run.
- **3072 vs 768 dimensions:** 768 is 4× smaller with a 1-question difference. We would use it at a million chunks;
  at 92 chunks (1.1 MB) there's nothing to save.

## 5. Sample questions and retrieved context

Produced by `python run_samples.py`. **Full retrieved text of every chunk:** [outputs/retrieval_samples.md](outputs/retrieval_samples.md).
The search here runs on the raw question with k = 4. (Inside the agent, the LLM writes its own search query; see §7.)

| Question | Type | Top 4 chunks (section, cosine similarity) | Best screenshot (similarity) |
|---|---|---|---|
| How do I add a page to the navigation? | docs | **Writing your docs > Configure Pages and Navigation** (part 1: 0.736, part 2: 0.730); Configuration > nav (part 1: 0.703, part 2: 0.694) | multipage.png 0.413, not attached |
| How do I deploy my documentation to GitHub Pages? | docs | **Deploying > GitHub Pages > Project Pages** 0.788; GitHub Pages 0.783; Organization and User Pages 0.763; Custom Domains 0.745 | readthedocs.png 0.443, attached ⚠ |
| How do I switch the mkdocs theme to dark mode? | docs + screenshot | **Choosing your Theme > mkdocs** 0.772; Choosing your Theme 0.730; mkdocs (part 2) 0.713; Customizing > Using the docs_dir 0.693 | **color_mode_toggle_menu.png 0.518, attached** |
| What's today's date? | time | (unrelated: Installation > Requirements 0.577 …) | site-name.png 0.319, not attached |
| Give me the `copyright` line … with the current year | both | **Configuration > Project information > copyright** 0.736; mkdocs theme 0.694; … | mkdocs_theme_dark_mode.png 0.396, not attached |
| Hi, what can you help me with? | none | (unrelated: User Guide 0.638 …) | search.png 0.338, not attached |
| How do I add a shopping cart to my MkDocs site? | not in docs | (no right chunk: User Guide 0.697; Read the Docs 0.682 …) | readthedocs.png 0.452, attached ⚠ |

**What the samples show:**
- For docs questions, the **right section comes first**, and both parts of a long section come back together (k = 4 leaves room for that).
- Each chunk starts with its **heading path** (e.g. `[Configuration > Project information > copyright]`), which the LLM uses to cite the page.
- Related chunks score **0.69–0.79**; unrelated questions top out around **0.58–0.70**. The scores overlap, so a fixed cut-off
  can't decide "is this in the docs?" on its own. That's why the **LLM** decides whether to search and whether the result answers the question.
- ⚠ **Known limit of the screenshot threshold:** `readthedocs.png` was attached to two questions it doesn't help with
  (0.443 and 0.452, just above 0.42). Right screenshots score 0.43–0.52, so the groups overlap. See
  [DESIGN_DECISIONS.md §10](DESIGN_DECISIONS.md#10-screenshots-bonus-1--gemini-embedding-2-not-clip) for why 0.42 is still the best measured trade-off.
  In the real agent run (§7), the LLM rewrote these questions into short queries ("deploy GitHub Pages", "shopping cart"),
  and neither got a screenshot.

## 6. The agent

A LangGraph `StateGraph` over `MessagesState` (`agent.py`):

![Agent graph](outputs/agent_graph.png)

- **`agent` node**: `gemini-3.5-flash-lite` with both tools bound (`bind_tools`) and a system prompt that says when to
  use each tool. Chosen by measuring tool choice: 12/12 right tools and 14× faster than gemini-3.5-flash ([§11](DESIGN_DECISIONS.md#11-chat-model--gemini-35-flash-lite)).
- **`tools_condition`**: if the model's reply contains a tool call, go to `tools`; otherwise end.
- **`tools` node** (`ToolNode`): runs the Python function, returns a `ToolMessage`, and goes **back to the agent**.
  This loop lets the agent use several tools before answering.
- **Checkpointer** (`InMemorySaver`): short-term memory per `thread_id` (follow-up questions in the app).
- `search_mkdocs_docs` uses `response_format="content_and_artifact"`: the LLM reads the text, and the screenshot
  paths ride along as an *artifact* that only the app uses.
- `get_time` uses IANA time zones (`zoneinfo` + `tzdata`) and returns a clear message for an invalid zone instead of crashing.

## 7. Agent traces

Produced by `python run_samples.py` with `gemini-3.5-flash-lite`, each question in a new thread.
**Full traces with every answer:** [outputs/agent_traces.md](outputs/agent_traces.md) (machine-readable: [agent_traces.json](outputs/agent_traces.json)).

| # | Question | Expected | Tool calls (arguments) | Final answer (short) |
|---|---|---|---|---|
| 1 | How do I add a page to the navigation? | docs | `search_mkdocs_docs(query="add page to navigation")` | Add pages under `nav:` in `mkdocs.yml`, with YAML examples and sub-sections; cites *Configure Pages and Navigation* |
| 2 | How do I deploy my documentation to GitHub Pages? | docs | `search_mkdocs_docs(query="deploy GitHub Pages")` | `mkdocs gh-deploy`; separate steps for Project Pages vs Organization/User Pages |
| 3 | How do I switch the mkdocs theme to dark mode? | docs + screenshot | `search_mkdocs_docs(query="dark mode theme")` → screenshot `color_mode_toggle_menu.png` | `theme: color_mode: dark`, or `auto` + `user_color_mode_toggle: true` |
| 4 | What's today's date? | time | `get_time(timezone="UTC")` | "Today's date is Wednesday, 9 December 2026." |
| 5 | Give me the `copyright` line for my mkdocs.yml with the current year. | both | `get_time(timezone="UTC")`, then `search_mkdocs_docs(query="copyright")` | `copyright: Copyright &copy; 2026, Your Name`; cites *Project information > copyright* |
| 6 | Hi, what can you help me with? | none | none | Lists what it can help with (install, config, writing, deploying) |
| 7 | How do I add a shopping cart to my MkDocs site? | not in docs | `search_mkdocs_docs(query="shopping cart")`, `search_mkdocs_docs(query="ecommerce cart")` | Says the docs have **no** shopping-cart feature; suggests embedding a third-party widget |

**Example of one full trace (question 5, both tools):**

```text
user      Give me the `copyright` line for my mkdocs.yml with the current year.
agent  -> get_time({"timezone": "UTC"})
tools  <- Wednesday 09 December 2026, 09:44:15 (UTC, UTC+0000)
agent  -> search_mkdocs_docs({"query": "copyright"})
tools  <- [Configuration > Project information > copyright] ...; [User Guide] ...; [... > site_author] ...; [Writing your docs > File layout] ...
agent     According to the Configuration > Project information > copyright section ...
          copyright: Copyright &copy; 2026, Your Name
```

**What the traces show:**
- **7 of 7 used the expected tools.** The agent skipped tools for the greeting and used both tools when it needed both.
- **The LLM rewrites the question** into a short search query ("Give me the `copyright` line…" → `"copyright"`).
- **It retries with different words when the first search finds nothing** (question 7: "shopping cart" → "ecommerce cart"),
  then says the docs don't cover it instead of making up an MkDocs feature. The third-party suggestions in that answer come
  from the model's general knowledge, not the docs, and the answer makes that clear.
- **Answers cite the section with a link** to mkdocs.org, built from the chunk's heading path and URL metadata.

## Bonus

1. **Multimodal embeddings:** the screenshots from `docs/img/` are embedded with `gemini-embedding-2`. CLIP was
   tried first and found the right screenshot only 50% of the time, vs 90%. The search tool attaches the best
   screenshot when it's similar enough, and the app shows it. `IMAGE_EMBEDDER=clip` in `.env` switches back to CLIP for comparison.
2. **Running application:** `streamlit run app.py`. A chat with example buttons, the tool calls (name, arguments,
   result) in fold-out boxes, the screenshots, and the answers.

**The app running** (`streamlit run app.py`, tested on 9 December 2026):

| Docs question + screenshot (bonus 1 in the app) | Both tools in one answer |
|---|---|
| ![App: dark mode question with screenshot](outputs/app_screenshot_docs.jpg) | ![App: copyright question calls get_time and search](outputs/app_screenshot_both_tools.jpg) |

**Memory across turns:** the follow-up *"And how do I add the author name too?"* only makes sense after the copyright
question. The agent understood it (thread memory through the checkpointer), searched `site_author`, and combined both settings:

![App: follow-up question](outputs/app_screenshot_followup.jpg)

Each 🔧 box opens to show the tool's result (e.g. `Wednesday 09 December 2026, 09:46:50 (UTC, UTC+0000)`).
