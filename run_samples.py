"""Step 4: produce the evidence for the README (deliverables 5, 6 and 7).

    python run_samples.py

Writes to outputs/:
    agent_graph.png / agent_graph.mmd   the picture of the graph        (deliverable 6)
    retrieval_samples.md                question -> context from Chroma  (deliverable 5)
    agent_traces.md                     tools called, arguments, answer  (deliverable 7)
"""
import json
import sys
import time

from langchain_core.messages import AIMessage, ToolMessage

from agent import ask, build_agent, text_of
from config import CHAT_MODEL, EMBED_MODEL, IMAGE_MIN_SCORE, output_dir
from retrieval import search_images, search_text

QUESTIONS = [
    ("Docs only", "How do I add a page to the navigation?"),
    ("Docs only", "How do I deploy my documentation to GitHub Pages?"),
    ("Docs + screenshot (bonus)", "How do I switch the mkdocs theme to dark mode?"),
    ("Time only", "What's today's date?"),
    ("Both tools", "Give me the `copyright` line for my mkdocs.yml with the current year."),
    ("No tool", "Hi, what can you help me with?"),
    ("Not in the docs", "How do I add a shopping cart to my MkDocs site?"),
]
PAUSE = 8   # seconds between questions: the free tier allows only a few requests per minute


def save_graph(graph):
    drawable = graph.get_graph()
    (output_dir() / "agent_graph.mmd").write_text(drawable.draw_mermaid(), encoding="utf-8")
    try:
        (output_dir() / "agent_graph.png").write_bytes(drawable.draw_mermaid_png())
        print("saved outputs/agent_graph.png")
    except Exception as error:   # draw_mermaid_png uses the mermaid.ink website
        print("PNG not saved (offline?):", error)


def retrieval_report() -> str:
    lines = ["# Retrieval samples (deliverable 5)\n",
             f"Embedding model `{EMBED_MODEL}` + Chroma (cosine). For each question: the top chunks "
             "Chroma returned, and the best CLIP screenshot if its similarity passed the threshold.\n",
             "The search is run on the raw question here. Inside the agent, the LLM writes its own "
             "search query (see agent_traces.md). For time-only and no-tool questions the agent "
             "does not search at all; they are shown to compare the scores.\n"]
    for kind, question in QUESTIONS:
        lines.append(f"\n## {question}\n\n*{kind}*\n")
        for i, hit in enumerate(search_text(question), 1):
            lines.append(f"**{i}. `{hit['source']}` > {hit['section']}** (cosine similarity {hit['score']}, "
                         f"part {hit['part']})\n")
            lines.append("```text\n" + hit["text"].replace("```", "'''") + "\n```\n")
        images = search_images(question, k=1, min_score=0)
        for img in images:
            lines.append(f"Best screenshot: `img/{img['file']}`, CLIP similarity {img['score']} "
                         f"({'attached' if img['score'] >= IMAGE_MIN_SCORE else 'below threshold, not attached'})\n")
    return "\n".join(lines)


def trace_report(graph) -> tuple[str, list]:
    lines = ["# Agent traces (deliverable 7)\n", f"Chat model `{CHAT_MODEL}`, each question in a new thread.\n"]
    records = []
    for n, (kind, question) in enumerate(QUESTIONS, 1):
        print(f"[{n}/{len(QUESTIONS)}] {question}")
        messages = ask(graph, question, thread=f"sample-{n}")
        calls, answer = [], ""
        for m in messages:
            if isinstance(m, AIMessage) and m.tool_calls:
                calls += [{"tool": c["name"], "args": c["args"]} for c in m.tool_calls]
            if isinstance(m, ToolMessage):
                images = (m.artifact or {}).get("images", []) if m.name == "search_mkdocs_docs" else []
                for c in reversed(calls):
                    if c["tool"] == m.name and "result" not in c:
                        c["result"] = text_of(m)
                        c["screenshots"] = [f"img/{i['file']}" for i in images]
                        break
            if isinstance(m, AIMessage) and not m.tool_calls:
                answer = text_of(m)
        records.append({"type": kind, "question": question, "tool_calls": calls, "answer": answer})

        lines.append(f"\n## {n}. {question}\n\n*Expected: {kind}*\n")
        if not calls:
            lines.append("**Tools called:** none\n")
        for c in calls:
            lines.append(f"**Tool:** `{c['tool']}`  **Arguments:** `{json.dumps(c['args'], ensure_ascii=False)}`\n")
            result = c.get("result", "")
            if c["tool"] == "search_mkdocs_docs":
                # each result block starts "Source: ...", its 2nd line is "[Page > Section]"
                heads = [part.splitlines()[1] for part in result.split("\n\n---\n\n") if part.startswith("Source:")]
                lines.append("Returned sections: " + "; ".join(f"`{h}`" for h in heads) + "\n")
                if c.get("screenshots"):
                    lines.append("Screenshot attached: " + ", ".join(f"`{s}`" for s in c["screenshots"]) + "\n")
            else:
                lines.append(f"Returned: `{result}`\n")
        lines.append("**Final answer:**\n\n" + "\n".join("> " + l for l in answer.splitlines()) + "\n")
        time.sleep(PAUSE)
    return "\n".join(lines), records


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    out = output_dir()
    graph = build_agent()
    save_graph(graph)
    (out / "retrieval_samples.md").write_text(retrieval_report(), encoding="utf-8")
    print("saved outputs/retrieval_samples.md")
    report, records = trace_report(graph)
    (out / "agent_traces.md").write_text(report, encoding="utf-8")
    (out / "agent_traces.json").write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    print("saved outputs/agent_traces.md and agent_traces.json")
