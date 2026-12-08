# Study guide: how this project works, step by step

This file is for **understanding and explaining** the project. The README is for the grader.
Each step answers four questions: **What we did · Why · What it changes in the project · What comes next.**

---

## Step 0. The big picture (read this first)

**The goal:** a chatbot that answers questions about MkDocs (a tool that turns Markdown files into a documentation website). It must answer from the *real* MkDocs guide, and it must know today's date.

**Two problems with a plain LLM** (from the lab):

1. It doesn't know *our* documents, or it remembers them vaguely and invents details (hallucination).
2. It has no clock. It can't know today's date.

**Two fixes = two tools:**

| Problem | Fix | Tool |
|---|---|---|
| Doesn't know the docs | **RAG**: find the right paragraphs and paste them into the prompt | `search_mkdocs_docs` |
| No clock | A Python function that reads the computer's clock | `get_time` |

**The agent** is the LLM plus a loop around it. The LLM decides *if* it needs a tool and *which* one. Our code runs the tool and gives the result back. Then the LLM writes the answer.

**The whole pipeline:**

```
OFFLINE (once):   Markdown files ──clean──► chunks ──Gemini embedding──► Chroma (text)
                  Screenshots ──────────────────────CLIP embedding────► Chroma (images)

ONLINE (each question):
  user ─► agent (Gemini LLM) ─► needs docs? ─► search_mkdocs_docs ─► top 4 chunks + screenshot
                             └► needs date? ─► get_time ─► "Tuesday 08 December 2026 ..."
                             ─► reads the results ─► final answer
```

**Local or Google Colab?** Everything runs **locally** on a normal laptop, no GPU needed:

- The LLM and the text embeddings run on **Google's servers** through the free API. Your laptop only sends text over the internet.
- **Chroma** is a small database saved in a folder (`chroma_db/`).
- **CLIP** is a small image model (about 600 MB). On a CPU it embeds the 10 screenshots in a few seconds.

Colab would work too, but it gives you nothing extra here. It's also worse for the Streamlit app, because Colab can't easily open a web page on `localhost`.

---

## Step 1. Project setup and data

**What we did**
- Created the folder `image-12th-assignment` with a git repository inside.
- Downloaded the MkDocs repository and kept only what the assignment uses: the 9 user-guide pages (`data/mkdocs/user-guide/*.md`), the screenshots (`data/mkdocs/img/`) and the MkDocs license.
- Created a Python *virtual environment* (`.venv`), a private box of packages for this project, and installed the packages from `requirements.txt`.
- Put every setting (paths, model names, chunk size) in one file: `config.py`.

**Why**
- Keeping a snapshot of the docs inside the repo means the grader gets *exactly* the same data, even if MkDocs changes its docs tomorrow.
- One config file means you change a model name in one place, not five.
- The API key goes in `.env`, which `.gitignore` keeps out of GitHub. A key pushed to GitHub is a leaked key.

**What it changes:** nothing runs yet. We now have the raw material (text + images) and the tools.

**Next:** turn the raw pages into clean, small pieces (chunks).

---

## Step 2. Cleaning and chunking (`chunking.py`) → deliverables 1 and 2

### Why chunk at all?
An embedding is **one vector for a whole piece of text**, a kind of "average meaning". Embed a whole page about 40 settings and the vector is a blurry mix of all 40, so it matches no question well. Embed one section about *one* setting and the vector is sharp. Small, single-topic chunks also mean we paste only the useful paragraphs into the prompt.

### The chunking method: by headings, with a size limit
1. **Split each page at its headings** (`##`, `###`, `####`). MkDocs authors already split pages by topic. In `configuration.md` every setting (`site_name`, `nav`, `copyright`...) has its own `###` heading, so **one chunk = one setting**.
2. **Add the heading path to each chunk**: `[Configuration > Project information > copyright]`. A chunk that only says "Set the copyright information..." would lose which page it belongs to. The path puts that context back, and it is embedded too, so a question that names "copyright" also matches it by the title.
3. **If a section is longer than 2000 characters**, split it again at blank lines (paragraph breaks) and repeat the last paragraph at the start of the next piece. This is the **overlap**: an idea that sits on the border is not cut in half.
4. **Skip empty sections**, e.g. `## Project information`, which is only a title above its `###` children.
5. **Code blocks are never cut**, and `#` lines *inside* code blocks are not treated as headings. In YAML, `# comment` is a comment! The chunker tracks when it is inside a ```` ``` ```` block.

*Alternatives we did not choose:* fixed-size chunks (every 500 characters) cut sentences and YAML examples in the middle. Splitting by sentence makes chunks too small to answer "how do I...".

### Cleaning: remove noise, keep meaning
| Removed or changed | Example | Why |
|---|---|---|
| Link URLs (keep the link text) | `[docs_dir](configuration.md#docs_dir)` → `docs_dir` | The URL is noise for the meaning. The text is what a reader sees |
| Reference-link lines | `[Getting Started]: ../getting-started.md` | Pure addresses, no meaning |
| HTML tags | `<div class="carousel-item">` | Layout code, not content |
| Images → their description | `![Add Python to PATH](../img/...)` → `(screenshot: Add Python to PATH)` | The words still help the search; the picture itself goes to CLIP (bonus) |
| Callout markers normalized | `> NOTE:` → `Note:` and `!!! note "Title"` → `Note: Title` | The markup symbols are noise, but the word "Note"/"Warning" carries meaning |
| Anchors | `{ #mkdocs-locale }` | Only used to build web links |
| Bold markers, `---` lines, extra blank lines | `**default**` → `default` | Formatting only |
| Plugin directives | `::: mkdocs-click` (all of `cli.md`) | It's a placeholder, filled in only when the site is built. It has no text |
| **Kept as-is:** code blocks and inline code | ```` ```yaml nav: ...``` ```` | **This is often the answer** ("what do I write in mkdocs.yml?") |

**What it changes:** the 9 pages become about 100 clean chunks, each about one topic, each with its source file, section name and a link to the real page on mkdocs.org.

**Next:** turn each chunk into numbers (an embedding) and store them.

---

## Step 3. Embeddings and the vector database (`retrieval.py`, `build_index.py`) → deliverables 3 and 4

### Embedding model: Gemini `gemini-embedding-001`
- An **embedding** turns text into a list of numbers (a vector, here **3072 numbers**). Texts with similar *meaning* get vectors that point in similar directions, even with different words ("ship code to prod" ≈ "deploy").
- **Why Gemini:** free with an AI Studio key, strong on English and on technical text, and it accepts long inputs (2048 tokens), so whole sections fit.
- **Task types:** Gemini makes the vector a bit differently for a *document* (`RETRIEVAL_DOCUMENT`) and for a *question* (`RETRIEVAL_QUERY`). A question ("how do I...?") and the paragraph that answers it are worded very differently; the task types are trained to bring them closer. LangChain uses the right one automatically: `embed_documents()` for chunks, `embed_query()` for questions.
- **Free key vs. GCP:** the key comes from **Google AI Studio** (aistudio.google.com). That is *not* Google Cloud / Vertex AI, so no billing account and no $300 credit are involved.

### Vector database: Chroma, with cosine distance
- In the lab we used `InMemoryVectorStore`: vectors live in RAM and disappear when the notebook stops, so every run re-embeds everything (and spends API quota).
- **Chroma** saves the vectors **to disk** (`chroma_db/`). We embed once with `build_index.py`; the agent and the app just open the folder. No server to install: it's a Python package.
- **Distance metric: cosine.** Chroma's *default* is `l2` (Euclidean). We set `{"hnsw:space": "cosine"}` on purpose, because for text embeddings only the **direction** (meaning) matters, not the length (lab section 13). Google's own Gemini embedding examples also compare vectors with cosine similarity.
- Chroma returns a cosine **distance** = `1 − cosine similarity`. So distance 0 = same meaning. We convert it back: `similarity = 1 − distance`.
- **HNSW** (the "hnsw" in the setting) is the search index Chroma uses. Instead of comparing the question with every vector, it walks a graph of neighbours and finds the closest ones fast. With 100 chunks it doesn't matter; with a million it does.

### Bonus 1: images with CLIP (a multimodal embedding)
- **CLIP** (by OpenAI) was trained on 400 million (image, caption) pairs so that **a picture and a sentence describing it get close vectors**. Text and images live in **one shared space**, so a text question can be compared directly with a screenshot.
- We embed the 10 screenshots with CLIP's image encoder (512 numbers each) into a **second Chroma collection**, `mkdocs_images`.
- **Why a separate collection?** Gemini vectors (3072 numbers) and CLIP vectors (512) come from two different models: different sizes and different meanings for each number. Comparing them is meaningless, like comparing a temperature with a weight.
- At question time, the question is also embedded with **CLIP's text encoder** and compared with the screenshots. If the best one passes a similarity threshold (**0.31**), the tool attaches it, and the Streamlit app displays it.
- **How we picked 0.31:** we tested 10 questions. CLIP's scores bunch together between 0.21 and 0.35, because CLIP learned from everyday photos with captions, not from screenshots of web pages. Off-topic questions ("What's today's date?") still scored about 0.23, and some wrong screenshots scored 0.30. The right matches ("dark mode" → the color-mode screenshots, "Add Python to PATH" → the Windows installer) scored 0.31 to 0.35. So 0.31 keeps the good matches and drops the noise. **This is an honest limitation to mention:** CLIP is weak on screenshots of text-heavy UIs.
- The `.svg` diagram is skipped: CLIP needs pixels, and an SVG is drawing instructions.
- *Link to this course:* this is image processing in practice. An image is turned into a feature vector, and we compare vectors with a distance metric, as in classic pattern recognition (nearest neighbour). The difference: the features are learned by a neural network, not hand-made like color histograms or edges.

**What it changes:** the project now has "memory of the docs" on disk: about 100 text vectors and 10 image vectors, searchable by meaning.

**Next:** give the LLM a tool that searches it, and build the agent.

---

## Step 4. The agent (`agent.py`) → deliverable 6

### The two tools
- `search_mkdocs_docs(query)`: embeds the query with Gemini, gets the **top 4** chunks from Chroma, also asks the CLIP collection for a screenshot, and returns them as text, each with its source and link.
  It uses `response_format="content_and_artifact"`: the **content** (text) goes to the LLM; the **artifact** (screenshot paths) is extra data for the app, and the LLM never sees it.
- `get_time(timezone)`: reads the clock with Python's `datetime` in the requested time zone (e.g. `Africa/Cairo`). On Windows we installed `tzdata`, because Windows has no built-in time-zone database.
- **The docstring is the instruction manual for the LLM.** `bind_tools` sends the tool's name, its description and its arguments to the model. A vague description gives an agent that doesn't call the tool.

### The graph (LangGraph)
```
START → agent ─(tool call?)─ yes → tools → agent → ...
               └──────────── no  → END
```
- **State** = the list of messages (`MessagesState`).
- **`agent` node**: calls Gemini with the system prompt plus the conversation. Gemini answers either with text (done) or with a **tool call request** like `get_time(timezone="UTC")`.
- **`tools_condition`**: the routing rule. If the last message asks for a tool, go to `tools`, otherwise go to `END`.
- **`tools` node (ToolNode)**: runs the Python function and adds the result as a `ToolMessage`. Then it goes **back to the agent**, so the LLM can read the result, call another tool, or answer. That loop is what makes it an *agent* and not a fixed pipeline.
- **Checkpointer (`InMemorySaver`)**: short-term memory. Messages are saved per `thread_id`, so in the app a follow-up question ("and how do I change its order?") knows the earlier messages.

### Chat model: Gemini Flash
- Free tier, fast, and good at choosing tools. The lab showed the local 4B model skipping tools or inventing time zones. A bigger model fixes most of that.
- `temperature=0`: the most likely answer every time, so the results are repeatable for the report.

### "Agentic RAG" vs plain RAG (the lab's section 15)
Plain RAG *always* searches, even for "hi". Here **the LLM decides**: it searches only for MkDocs questions, it **rewrites** the question into a good search phrase (see the traces: "Give me the copyright line..." becomes `search_mkdocs_docs(query="copyright")`), and it can combine tools.

**What it changes:** we now have a working agent you can ask in the terminal: `python agent.py "your question"`.

**Next:** run the sample questions and record what happened (the evidence for the grader).

---

## Step 5. Sample questions and traces (`run_samples.py`) → deliverables 5 and 7

- Runs 7 questions that cover every required case: docs only, time only, both tools, no tool, plus a docs question with a screenshot and one question that is *not* in the docs (does it admit it?).
- **`outputs/retrieval_samples.md`** (deliverable 5): for each question, the 4 chunks Chroma returned, with their cosine similarity, and the best screenshot. Notice the scores: on-topic questions get clearly higher similarity than "What's today's date?".
- **`outputs/agent_traces.md`** (deliverable 7): for each question, which tools the agent called, with which arguments, what came back, and the final answer.
- **`outputs/agent_graph.png`** (deliverable 6): the picture of the graph.
- It waits a few seconds between questions because the free tier allows only a few requests per minute.

---

## Step 6. Bonus 2: the Streamlit app (`app.py`)

- `streamlit run app.py` opens a chat page at `http://localhost:8501`.
- It shows each tool call (name + arguments + result) in a fold-out box, then the screenshot (if any), then the answer.
- **How Streamlit works:** it **re-runs the whole script** on every click. So:
  - `@st.cache_resource` builds the agent **once** and reuses it (otherwise it would rebuild on every message).
  - `st.session_state` keeps the chat history and the `thread_id` between re-runs.

---

## Questions you might be asked (short answers)

- **What is RAG?** Retrieve the relevant text, Augment the prompt with it, Generate the answer. The model answers from *our* documents instead of from memory.
- **Why not fine-tune?** Expensive and slow to update, and models are bad at memorizing exact facts. RAG updates the moment a doc changes (just re-run `build_index.py`), and it can cite its sources.
- **Why heading-based chunks?** The docs are already organized by topic under headings. One chunk = one topic gives sharp embeddings and clean context.
- **Why keep code blocks?** They often *are* the answer (the YAML to write).
- **Why cosine?** For text embeddings only the direction (meaning) matters. Chroma defaults to L2, so we changed it.
- **Cosine vs. L2 here?** Gemini's 3072-dimension vectors are normalized (length 1). Then cosine, dot product and L2 give the **same ranking**: L2² = 2 − 2·cos. Cosine is still the safe choice if vectors are not normalized (e.g. if you shrink Gemini to 768 dimensions).
- **What is top-k?** How many chunks we return (4). Too few and the answer can be missed; too many and the prompt fills with noise and costs more tokens.
- **What is a tool call?** The LLM can't run code. It outputs a structured request (tool name + JSON arguments). LangGraph's ToolNode runs the function and returns the result as a message.
- **How does the agent know when to use a tool?** From the tool descriptions (docstrings) and the system prompt. It's the model's own decision, which is why we record traces.
- **Why two Chroma collections?** Different models → different vector spaces → vectors can't be compared.
- **How does CLIP match text to images?** It was trained with *contrastive learning*: matching (image, caption) pairs are pulled together, non-matching pairs are pushed apart. So both encoders map into one shared space.
- **Where does each part run?** Gemini (chat + text embeddings): Google's servers. Chroma, CLIP, the agent loop, Streamlit: your laptop.
- **Is the key safe?** It's in `.env`, listed in `.gitignore`, so it is never committed. `.env.example` shows the format without a real key.
