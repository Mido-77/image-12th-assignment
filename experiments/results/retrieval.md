# Retrieval experiments

Test set: 36 labelled questions (`experiments/testset.py`). Hit@k = the right section is in the top k results. MRR = 1/rank of the first right result, averaged (1.0 = always first). Context tokens = size of the top-4 chunks sent to the LLM.

## 1. Chunking method

| Option | chunks | avg chunk chars | Hit@1 | Hit@4 | MRR@10 | context tokens |
|---|---|---|---|---|---|---|
| Whole page (1 chunk per page) | 9 | 9659 | 67% | 94% | 0.768 | 13241 |
| Fixed size 500 chars, overlap 50 | 197 | 488 | 28% | 75% | 0.470 | 495 |
| Fixed size 1000 chars, overlap 100 | 101 | 951 | 39% | 83% | 0.604 | 961 |
| Recursive splitter 1000, overlap 100 | 104 | 857 | 31% | 86% | 0.569 | 871 |
| Headings, no heading path | 92 | 955 | 92% | 100% | 0.958 | 960 |
| Headings + path, max 1000 | 140 | 710 | 81% | 100% | 0.903 | 720 |
| **Headings + path, max 2000 (ours)** | 92 | 1007 | 94% | 100% | 0.972 | 1046 |
| Headings + path, max 4000 | 78 | 1138 | 97% | 100% | 0.986 | 1307 |
| Headings + path, max 2000, no overlap | 92 | 972 | 94% | 100% | 0.972 | 989 |
| Headings + path, max 2000, tiny page intros kept alone | 96 | 965 | 92% | 100% | 0.958 | 963 |

## 2. Cleaning

| Option | chunks | avg chunk chars | Hit@1 | Hit@4 | MRR@10 | context tokens |
|---|---|---|---|---|---|---|
| Raw Markdown (no cleaning) | 96 | 1060 | 92% | 100% | 0.958 | 1101 |
| **Cleaned (ours)** | 92 | 1007 | 94% | 100% | 0.972 | 1046 |

## 3. Embedding model, keyword and hybrid search

| Option | runs | dims | Hit@1 | Hit@4 | MRR@10 | ms per query |
|---|---|---|---|---|---|---|
| **gemini-embedding-001 + task types (ours)** | API | 3072 | 94% | 100% | 0.972 | 1037 |
| gemini-embedding-001, no task types | API | 3072 | 81% | 100% | 0.903 | 935 |
| gemini-embedding-2 + task types | API | 3072 | 83% | 100% | 0.912 | 997 |
| bge-base-en-v1.5 | local | 768 | 78% | 97% | 0.880 | 60 |
| bge-small-en-v1.5 | local | 384 | 81% | 97% | 0.881 | 32 |
| all-MiniLM-L6-v2 | local | 384 | 69% | 92% | 0.784 | 32 |
| BM25 keyword search (no embeddings) | local | - | 50% | 69% | 0.590 |  |
| Hybrid: Gemini + BM25 (RRF) | API+local | 3072 | 67% | 92% | 0.783 |  |

## 4. Distance metric

Full 3072-dim vectors: cosine, dot and L2 give the same top-10 order: **True**

| Option | avg vector length | Hit@1 | Hit@4 | MRR@10 |
|---|---|---|---|---|
| 3072 dims, cosine | 1.000 | 94% | 100% | 0.972 |
| 3072 dims, dot | 1.000 | 94% | 100% | 0.972 |
| 3072 dims, l2 | 1.000 | 94% | 100% | 0.972 |
| 3072 dims, l1 | 1.000 | 89% | 100% | 0.944 |
| 256 dims, cosine | 0.388 | 86% | 100% | 0.924 |
| 256 dims, dot | 0.388 | 42% | 89% | 0.640 |
| 256 dims, l2 | 0.388 | 86% | 100% | 0.924 |
| 256 dims, l1 | 0.388 | 86% | 100% | 0.931 |

## 5. Top-k

3 questions have their answer spread over 2+ chunks: How do I add a page to the navigation?; How do I add my own stylesheet to the site?; How can I put a title and other metadata at the top of a Markdown file?

| k | Hit@k | all parts found (multi-chunk questions) | context tokens |
|---|---|---|---|
| 1 | 94% | 0% | 277 |
| 2 | 100% | 33% | 543 |
| 3 | 100% | 100% | 794 |
| 4 | 100% | 100% | 1046 |
| 5 | 100% | 100% | 1317 |
| 6 | 100% | 100% | 1588 |
| 7 | 100% | 100% | 1808 |
| 8 | 100% | 100% | 2075 |
| 9 | 100% | 100% | 2323 |
| 10 | 100% | 100% | 2597 |

## 6. Embedding size

| Option | KB per vector | index size (92 chunks) | per 1M chunks | Hit@1 | Hit@4 | MRR@10 |
|---|---|---|---|---|---|---|
| 3072 dims | 12.000 | 1104 KB | 12.0 GB | 94% | 100% | 0.972 |
| 1536 dims | 6.000 | 552 KB | 6.0 GB | 89% | 100% | 0.944 |
| 768 dims | 3.000 | 276 KB | 3.0 GB | 92% | 100% | 0.958 |
| 256 dims | 1.000 | 92 KB | 1.0 GB | 86% | 100% | 0.924 |
| 128 dims | 0.500 | 46 KB | 0.5 GB | 81% | 100% | 0.891 |

Local truncation vs asking the API for 768 dims: cosine = 1.0000; the API's 768-dim vector has length 0.580 (not normalized).


## 7. Best cosine score: on-topic vs off-topic questions

- on-topic best (mean): 0.740
- on-topic best (min): 0.677
- off-topic best (mean): 0.580
- off-topic best (max): 0.638

- off-topic "What's today's date?": 0.577
- off-topic "Hi, what can you help me with?": 0.638
- off-topic "What is the capital of France?": 0.544
- off-topic "How do I bake a chocolate cake?": 0.557
- off-topic "How do I add a shopping cart to my website?": 0.584

## Per question (our final setup)

| Question | first right result at rank | top-1 chunk |
|---|---|---|
| How do I add a page to the navigation? | 1 | [Writing your docs > File layout > Configure Pages and Navigation] |
| How can I host my documentation on GitHub for free? | 1 | [Deploying your docs > GitHub Pages] |
| What command do I run to publish a project's docs to GitHub Pages? | 1 | [Deploying your docs > GitHub Pages > Project Pages] |
| I bought a domain name. How do I use it for my docs hosted on GitHub? | 1 | [Deploying your docs > GitHub Pages > Custom Domains] |
| How do I set the copyright notice shown on my site? | 1 | [Configuration > Project information > copyright] |
| Where does the generated HTML go after I build the site? | 2 | [Deploying your docs > Local Files] |
| How can I change the folder that holds my Markdown source files? | 1 | [Configuration > Build directories > docs_dir] |
| How do I make the default theme use dark colors? | 1 | [Choosing your Theme > mkdocs] |
| How can readers switch between light and dark mode themselves? | 1 | [Choosing your Theme > mkdocs] |
| How do I add my own stylesheet to the site? | 1 | [Customizing Your Theme > Using the docs_dir] |
| Can I add custom JavaScript to every page? | 1 | [Configuration > Build directories > extra_javascript] |
| How do I make the build stop when there is a warning? | 1 | [Configuration > Live Reloading > strict] |
| What address and port does the local preview server use? | 1 | [Configuration > Live Reloading > dev_addr] |
| How do I keep some files out of the built site entirely? | 1 | [Configuration > Documentation layout > exclude_docs] |
| How can I have draft pages that show while I edit but are not published? | 1 | [Configuration > Documentation layout > draft_docs] |
| How do I turn on extra Markdown features such as admonitions? | 1 | [Configuration > Formatting options > markdown_extensions] |
| Can a value in mkdocs.yml come from an environment variable? | 1 | [Configuration > Special YAML tags > Environment variables] |
| Several of my sites share the same settings. Can they use one common config file? | 1 | [Configuration > Configuration Inheritance] |
| How do I install MkDocs? | 1 | [MkDocs Installation > Installing MkDocs] |
| What software do I need before I can install MkDocs? | 1 | [MkDocs Installation > Requirements] |
| How do I link from one page of my docs to another page? | 1 | [Writing your docs > Writing with Markdown > Internal links > Linking to pages] |
| How do I include a picture in one of my pages? | 1 | [Writing your docs > Writing with Markdown > Internal links > Linking to images and media] |
| How can I put a title and other metadata at the top of a Markdown file? | 1 | [Writing your docs > Writing with Markdown > Meta-Data] |
| How do I make a table in a page? | 1 | [Writing your docs > Writing with Markdown > Tables] |
| How do I write a block of code without indenting it? | 1 | [Writing your docs > Writing with Markdown > Fenced code blocks] |
| How do I replace just one part of the theme's HTML template? | 1 | [Customizing Your Theme > Using the theme custom_dir > Overriding Template Blocks] |
| How do I show the theme's interface in French? | 1 | [Localizing Your Theme > Usage] |
| How do I add an 'edit this page' link that points to my repository? | 2 | [Configuration > Project information > edit_uri] |
| Is there a free service other than GitHub that can host my docs? | 1 | [Deploying your docs > Read the Docs] |
| How do I get a custom 'page not found' page? | 1 | [Deploying your docs > 404 Pages] |
| Can people open the docs from files on their computer, without a web server? | 1 | [Deploying your docs > Local Files] |
| How do I change the language used by the built-in search? | 1 | [Configuration > Formatting options > plugins > Search] |
| What should I name the file for my homepage? | 1 | [Writing your docs > File layout > Index pages] |
| How can I run my own Python code during the build without making a plugin package? | 1 | [Configuration > Formatting options > hooks] |
| MkDocs warns that some pages are not in the nav. How do I silence that on purpose? | 1 | [Configuration > Documentation layout > not_in_nav] |
| What is the required setting that gives my project its title? | 1 | [Configuration > Project information > site_name] |