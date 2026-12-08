"""Step 3: the agent. A LangGraph graph with two tools (same harness idea as sections 9 and 15 of the lab).

    START -> agent --(asked for a tool?)--> tools -> agent -> ... -> END
                   +--(no tool call)------> END

The LLM never runs a tool itself. It answers with a *request* ("call get_time with
timezone=UTC"); the ToolNode runs the Python function and sends the result back.
"""
from datetime import datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from langchain_core.messages import SystemMessage
from langchain_core.tools import tool
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from config import CHAT_MODEL
from retrieval import format_context, search_images, search_text

SYSTEM = """You are the MkDocs Guide, an assistant that helps people build documentation websites with MkDocs.

Rules:
- For ANY question about MkDocs (installing, writing pages, navigation, mkdocs.yml options, themes,
  plugins, building, deploying), call search_mkdocs_docs first and answer from what it returns.
  Mention the page and section you used. If the results don't contain the answer, say so.
- Whenever the answer depends on the current date, year or time, call get_time. Never guess the date.
- Some questions need both tools (for example a config value that contains the current year).
- Greetings and small talk need no tools: answer directly and briefly.
- Give mkdocs.yml examples in ```yaml code blocks."""


# ------------------------------------------------------------------ tools ---

@tool(response_format="content_and_artifact")
def search_mkdocs_docs(query: str) -> tuple[str, dict]:
    """Search the official MkDocs user guide: installation, writing docs, the nav and other
    mkdocs.yml configuration options, themes, customization, localization, building and
    deploying. Use it for ANY question about how to use or configure MkDocs.
    `query` is a short search phrase describing what you need, e.g. "add page to navigation"."""
    text_hits = search_text(query)
    image_hits = search_images(query)
    # content  -> what the LLM reads
    # artifact -> extra data for the app (screenshot paths); the LLM never sees it
    return format_context(text_hits, image_hits), {"chunks": text_hits, "images": image_hits}


@tool
def get_time(timezone: str = "UTC") -> str:
    """Get the current date and time. Use it whenever the answer depends on today's date,
    the current year, or the current time. `timezone` is an IANA name such as "UTC",
    "Africa/Cairo" or "Europe/London"."""
    try:
        now = datetime.now(ZoneInfo(timezone))
    except (ZoneInfoNotFoundError, ValueError):
        return f"Unknown time zone '{timezone}'. Use an IANA name like 'UTC' or 'Africa/Cairo'."
    return now.strftime(f"%A %d %B %Y, %H:%M:%S ({timezone}, UTC%z)")


TOOLS = [search_mkdocs_docs, get_time]


# ------------------------------------------------------------------ graph ---

def build_agent(model: str = CHAT_MODEL):
    # No temperature: Google recommends the default (1.0) for Gemini 3 models; lower values can make them loop.
    llm = ChatGoogleGenerativeAI(model=model, max_retries=6)
    llm_with_tools = llm.bind_tools(TOOLS)     # tells the LLM which tools exist (name, description, args)

    def agent(state: MessagesState):
        return {"messages": [llm_with_tools.invoke([SystemMessage(SYSTEM)] + state["messages"])]}

    builder = StateGraph(MessagesState)
    builder.add_node("agent", agent)          # the brain
    builder.add_node("tools", ToolNode(TOOLS, handle_tool_errors=True))   # the hands
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)   # tool call? -> "tools", else -> END
    builder.add_edge("tools", "agent")        # after a tool, the agent reads the result
    return builder.compile(checkpointer=InMemorySaver())     # short-term memory per thread_id


def text_of(message) -> str:
    """Gemini can return the content as a list of parts; this always gives plain text."""
    content = message.content
    if isinstance(content, str):
        return content
    return "".join(p.get("text", "") if isinstance(p, dict) else str(p) for p in content)


def ask(graph, question: str, thread: str = "1") -> list:
    """Send one message; return only the messages produced for this turn."""
    config = {"configurable": {"thread_id": thread}}
    before = len(graph.get_state(config).values.get("messages", []))
    result = graph.invoke({"messages": [("user", question)]}, config)
    return result["messages"][before:]


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    graph = build_agent()
    question = " ".join(sys.argv[1:]) or "How do I add a page to the navigation?"
    for m in ask(graph, question):
        m.pretty_print()
