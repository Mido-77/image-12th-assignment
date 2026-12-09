"""Which chat model makes the best agent? Does it call the RIGHT tools?

    python experiments/run_agents.py [model ...]
    python experiments/run_agents.py --report      # rewrite the report only

Each question is labelled with the set of tools a good agent should call. A run is
correct when the agent calls exactly that set (it may call a tool more than once).
Needs the vector DB: run `python build_index.py` first.
"""
import json
import sys
import time

from langchain_core.messages import AIMessage

from common import RESULTS_DIR, table
from agent import ask, build_agent, text_of

S, T = "search_mkdocs_docs", "get_time"
CASES = [
    ("How do I add a page to the navigation?", {S}),
    ("How do I deploy my documentation to GitHub Pages?", {S}),
    ("How do I switch the mkdocs theme to dark mode?", {S}),
    ("How do I add a shopping cart to my MkDocs site?", {S}),
    ("What's today's date?", {T}),
    ("What time is it in Cairo right now?", {T}),
    ("How many days are left until the end of this year?", {T}),
    ("Give me the `copyright` line for my mkdocs.yml with the current year.", {S, T}),
    ("What year is it, and which mkdocs.yml setting adds a copyright notice?", {S, T}),
    ("Hi, what can you help me with?", set()),
    ("What is the capital of France?", set()),
    ("Thanks, that's all!", set()),
]
MODELS = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-3.1-flash-lite"]   # 3.8: only 20 requests/day free
PAUSE = 6   # seconds between questions (free-tier requests per minute)


def run_model(model):
    graph = build_agent(model)
    rows = []
    for n, (question, expected) in enumerate(CASES, 1):
        t = time.time()
        try:
            messages = ask(graph, question, thread=f"{model}-{n}-{time.time()}")
            error = ""
        except Exception as e:
            messages, error = [], str(e)[:120]
        seconds = time.time() - t
        calls = [(c["name"], c["args"]) for m in messages if isinstance(m, AIMessage) for c in m.tool_calls]
        answer = next((text_of(m) for m in reversed(messages) if isinstance(m, AIMessage) and not m.tool_calls), "")
        called = {name for name, _ in calls}
        rows.append({"model": model, "question": question, "expected": sorted(expected), "called": calls,
                     "correct": called == expected and not error, "seconds": round(seconds, 1),
                     "answer": answer[:400], "error": error})
        mark = "OK " if rows[-1]["correct"] else "BAD"
        print(f"  {mark} {seconds:5.1f}s  {question[:60]:60} -> {[c[0] for c in calls]} {error}")
        time.sleep(PAUSE)
    return rows


def write_report(everything):
    summary = []
    for model, rows in everything.items():
        ok = [r for r in rows if not r["error"]]
        summary.append({"Model": model,
                        "right tools": f"{sum(r['correct'] for r in rows)}/{len(rows)}",
                        "errors": sum(bool(r["error"]) for r in rows),
                        "avg seconds per question": round(sum(r["seconds"] for r in ok) / max(len(ok), 1), 1)})
    md = ["# Chat model experiment: does the agent call the right tools?\n",
          f"{len(CASES)} questions, each labelled with the tools it needs "
          "(docs only, time only, both, none). Correct = exactly the expected set of tools.\n",
          table(summary, ["Model", "right tools", "errors", "avg seconds per question"]),
          "\n`gemini-3.8-flash` was also a candidate but could not be measured: its free tier allows only "
          "**20 requests per day** (`GenerateRequestsPerDayPerProjectPerModel-FreeTier`), and one agent question "
          "needs 2-3 model calls, so the run stalled on 429 errors after a few questions.\n"]
    for model, rows in everything.items():
        md += [f"\n## {model}\n", table(
            [{"question": r["question"], "expected": ", ".join(r["expected"]) or "none",
              "called": ", ".join(f"{n}({json.dumps(a, ensure_ascii=False)})" for n, a in r["called"]) or "none",
              "ok": "yes" if r["correct"] else ("ERROR" if r["error"] else "no"), "s": r["seconds"]} for r in rows],
            ["question", "expected", "called", "ok", "s"])]
    (RESULTS_DIR / "agents.md").write_text("\n".join(md), encoding="utf-8")
    print("\nsaved experiments/results/agents.md")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    path = RESULTS_DIR / "agents.json"
    everything = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    if sys.argv[1:] != ["--report"]:   # --report: rewrite agents.md from the saved JSON, no API calls
        for model in sys.argv[1:] or MODELS:
            print(f"\n{model}")
            everything[model] = run_model(model)
            path.write_text(json.dumps(everything, indent=2, ensure_ascii=False), encoding="utf-8")
    write_report(everything)
