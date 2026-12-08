"""Step 1 of RAG: Load -> Clean -> Chunk the MkDocs user guide.

Chunking method: split each page at its Markdown headings (##, ###, ####),
so one chunk = one section = one topic. A section longer than MAX_CHUNK_CHARS
is split again at paragraph breaks, with one paragraph of overlap.
Every chunk starts with its heading path, e.g. [Configuration > Project information > copyright],
so it still makes sense when it is read alone.

Run `python chunking.py` to print statistics and a few example chunks.
"""
import re
from pathlib import Path

from langchain_core.documents import Document

from config import DOCS_BASE_URL, DOCS_DIR, MAX_CHUNK_CHARS, MIN_CHUNK_CHARS

FENCE = re.compile(r"^\s*(```|~~~)")                     # start or end of a code block
HEADING = re.compile(r"^(#{1,4})\s+(.+?)\s*#*\s*$")       # "# Title" ... "#### Title"
CODE_BLOCK = re.compile(r"(^[ \t]*```[^\n]*\n.*?^[ \t]*```[ \t]*$)", re.M | re.S)
REF_DEFINITION = re.compile(r"^[ \t]*\[([^\]]+)\]:[ \t]+(\S+).*$", re.M)


# ---------------------------------------------------------------- cleaning ---

def clean_markdown(text: str, refs: dict[str, str] | None = None) -> str:
    """Remove markup that adds noise to the embedding but keep every word a reader needs.

    Code blocks are kept exactly as they are: they hold the real answers (YAML, commands).
    """
    refs = refs or {}
    parts = CODE_BLOCK.split(text)
    # split() with a capture group gives: [prose, code, prose, code, ...]
    return "".join(part if i % 2 else _clean_prose(part, refs) for i, part in enumerate(parts)).strip()


def _clean_prose(text: str, refs: dict[str, str]) -> str:
    # Protect inline code like `<link>` or `**kwargs` so the rules below don't touch it.
    codes: list[str] = []
    def protect(m):
        codes.append(m.group(0))
        return f"\x00{len(codes) - 1}\x00"
    text = re.sub(r"`[^`\n]+`", protect, text)

    # Plugin directives that only work when the site is built (cli.md is just this).
    text = re.sub(r"^:::.*(?:\n[ \t]+.*)*", "", text, flags=re.M)
    # Reference-link definitions: "[Getting Started]: ../getting-started.md"
    text = REF_DEFINITION.sub("", text)
    # Images -> keep only the description (the pictures themselves go to the CLIP index).
    text = re.sub(r'<img[^>]*alt="([^"]*)"[^>]*>', r"(screenshot: \1)", text)
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"(screenshot: \1)", text)
    text = re.sub(r"^[ \t]+(\(screenshot:)", r"\1", text, flags=re.M)
    # Links -> keep the link text, drop the URL.
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)            # [text](url)
    text = re.sub(r"\[([^\]]+)\]\[[^\]]*\]", r"\1", text)           # [text][ref]
    text = re.sub(r"\[([^\]]+)\](?!\()",                            # [text] when "text" is a ref
                  lambda m: m.group(1) if m.group(1).lower() in refs else m.group(0), text)
    text = re.sub(r"<(https?://[^>\s]+)>", r"\1", text)             # <https://...> -> https://...
    # Attribute lists used for anchors: **`locale`**{ #mkdocs-locale }
    text = re.sub(r"\{\s*[#.][^}]*\}", "", text)
    # Leftover HTML tags (<div class="carousel">...)
    text = re.sub(r"</?[a-zA-Z][^>\n]*>", "", text)
    # Callouts. MkDocs writes "NOTE:" / "> WARNING:"; Material-style docs write '!!! note "Title"'.
    text = re.sub(r'^[ \t]*[!?]{3}\+?[ \t]*(\w+)(?:[ \t]+"([^"]*)")?',
                  lambda m: f"{m.group(1).capitalize()}: {m.group(2) or ''}".rstrip(), text, flags=re.M)
    text = re.sub(r"^([ \t]*>?[ \t]*)(NOTE|WARNING|TIP|DANGER|NEW|INFO|EXAMPLE):",
                  lambda m: m.group(1) + m.group(2).capitalize() + ":", text, flags=re.M)
    text = re.sub(r"^[ \t]*>[ \t]?", "", text, flags=re.M)          # blockquote markers
    text = re.sub(r"\*\*([^*\n]+)\*\*", r"\1", text)                # **bold** -> bold
    text = re.sub(r"^[ \t]*(-{3,}|\*{3,}|_{3,})[ \t]*$", "", text, flags=re.M)  # --- rules
    # Whitespace
    text = re.sub(r"[ \t]+$", "", text, flags=re.M)
    text = re.sub(r"\n{3,}", "\n\n", text)

    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m.group(1))], text)


def clean_heading(title: str) -> str:
    return _clean_prose(title, {}).replace("`", "").strip()


# ---------------------------------------------------------------- chunking ---

def slugify(title: str) -> str:
    """The anchor MkDocs gives a heading: 'Project information' -> 'project-information'."""
    slug = re.sub(r"[^\w\s-]", "", title.lower()).strip()
    return re.sub(r"[\s]+", "-", slug)


def split_sections(text: str) -> list[dict]:
    """Cut a page at its headings. Lines starting with '#' inside code blocks are
    YAML/shell comments, not headings, so code blocks are tracked."""
    sections = [{"level": 0, "title": "", "lines": []}]
    in_code = False
    for line in text.splitlines():
        if FENCE.match(line):
            in_code = not in_code
        match = None if in_code else HEADING.match(line)
        if match:
            sections.append({"level": len(match.group(1)), "title": clean_heading(match.group(2)), "lines": []})
        else:
            sections[-1]["lines"].append(line)
    return sections


def _blocks(text: str) -> list[str]:
    """Paragraphs separated by blank lines; a code block always stays in one piece."""
    blocks, current, in_code = [], [], False
    for line in text.splitlines():
        if FENCE.match(line):
            in_code = not in_code
        if not line.strip() and not in_code:
            if current:
                blocks.append("\n".join(current))
                current = []
        else:
            current.append(line)
    if current:
        blocks.append("\n".join(current))
    return blocks


def split_long(text: str, max_chars: int = MAX_CHUNK_CHARS, overlap: bool = True) -> list[str]:
    """Pack paragraphs into pieces of at most max_chars. Each new piece repeats the last
    paragraph of the previous one (overlap) so an idea cut in two is not lost."""
    if len(text) <= max_chars:
        return [text]
    pieces, current = [], []
    for block in _blocks(text):
        if current and len("\n\n".join(current + [block])) > max_chars:
            pieces.append("\n\n".join(current))
            repeat = current[-1] if overlap and len(current[-1]) < max_chars // 3 else None
            current = [repeat] if repeat else []
        current.append(block)
    if current:
        pieces.append("\n\n".join(current))
    return pieces


def chunk_page(path: Path, max_chars: int = MAX_CHUNK_CHARS, breadcrumb: bool = True,
               clean: bool = True, overlap: bool = True, min_chars: int = MIN_CHUNK_CHARS) -> list[Document]:
    """The options exist for the experiments (experiments/run_retrieval.py), which switch
    each design choice off to measure what it is worth. The defaults are our final choice."""
    text = path.read_text(encoding="utf-8")
    refs = {m.group(1).lower(): m.group(2) for m in REF_DEFINITION.finditer(text)}
    page_url = DOCS_BASE_URL + ("" if path.stem == "README" else path.stem + "/")

    chunks, heading_path, carry = [], {}, ""
    for section in split_sections(text):
        level, title = section["level"], section["title"]
        if level:
            heading_path = {lvl: t for lvl, t in heading_path.items() if lvl < level}
            heading_path[level] = title
        raw_body = "\n".join(section["lines"]).strip()
        body = clean_markdown(raw_body, refs) if clean else raw_body
        if not body:            # a heading with no text of its own, e.g. "## Project information"
            continue
        if carry:               # a tiny section before this one is glued to its start
            body, carry = carry + "\n\n" + body, ""
        if level <= 1 and len(body) < min_chars:
            # A tiny page intro ("A guide to installing MkDocs."): alone it would win
            # searches while holding no answer, so it is glued to the next section.
            carry = body
            continue
        path_text = " > ".join(heading_path[lvl] for lvl in sorted(heading_path)) or path.stem
        url = page_url + (f"#{slugify(title)}" if level > 1 else "")
        pieces = split_long(body, max_chars, overlap)
        for i, piece in enumerate(pieces):
            chunks.append(Document(
                page_content=f"[{path_text}]\n{piece}" if breadcrumb else piece,
                metadata={"source": f"user-guide/{path.name}", "section": path_text, "url": url,
                          "part": f"{i + 1}/{len(pieces)}"},
            ))
    return chunks


def load_chunks(**options) -> list[Document]:
    chunks = []
    for path in sorted(DOCS_DIR.glob("*.md")):
        chunks.extend(chunk_page(path, **options))
    return chunks


def image_captions() -> dict[str, dict]:
    """Which page shows each screenshot, and the alt text the authors wrote for it."""
    captions = {}
    for path in sorted(DOCS_DIR.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        found = re.findall(r"!\[([^\]]*)\]\(([^)]+)\)", text)
        found += [(alt, src) for src, alt in re.findall(r'<img[^>]*src="([^"]+)"[^>]*alt="([^"]*)"', text)]
        for alt, src in found:
            captions[Path(src).name] = {"alt": alt, "page": f"user-guide/{path.name}"}
    return captions


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    chunks = load_chunks()
    sizes = [len(c.page_content) for c in chunks]
    pages = len(list(DOCS_DIR.glob("*.md")))
    print(f"{len(chunks)} chunks from {pages} pages | chars: min {min(sizes)}, "
          f"avg {sum(sizes) // len(sizes)}, max {max(sizes)}\n")
    for c in chunks:
        print(f"{len(c.page_content):5}  {c.metadata['part']:>4}  {c.metadata['section']}")
    wanted = sys.argv[1] if len(sys.argv) > 1 else "copyright"
    for c in chunks:
        if c.metadata["section"].endswith(wanted):
            print("\n--- example chunk ---\n", c.metadata, "\n", c.page_content, sep="")
