"""Bonus 2: a chat web app for the agent.

    streamlit run app.py        -> opens http://localhost:8501

Streamlit re-runs this whole file on every click or message. That is why the agent is
built inside @st.cache_resource (built once, reused) and the chat history is kept in
st.session_state (survives the re-runs).
"""
import json
import uuid

import streamlit as st
from langchain_core.messages import AIMessage, ToolMessage

from agent import ask, build_agent, text_of
from config import CHAT_MODEL, CHROMA_DIR, EMBED_MODEL, IMAGE_MODEL, TEXT_COLLECTION

st.set_page_config(page_title="MkDocs Guide Agent", page_icon="📘")


@st.cache_resource
def get_agent():
    return build_agent()


def index_ready() -> bool:
    from retrieval import chroma_client
    try:
        return CHROMA_DIR.exists() and chroma_client().get_collection(TEXT_COLLECTION).count() > 0
    except Exception:
        return False


def show_turn(turn: dict, show_tools: bool):
    """Draw one assistant turn: its tool calls (optional), screenshots, then the answer."""
    with st.chat_message("assistant"):
        if show_tools:
            for call in turn["calls"]:
                with st.expander(f"🔧 {call['tool']}({json.dumps(call['args'], ensure_ascii=False)})"):
                    st.text(call["result"][:3000])
        for image in turn["images"]:
            st.image(image["path"], caption=f"img/{image['file']} (image similarity {image['score']})")
        st.markdown(turn["answer"])


# ------------------------------------------------------------------ page ---
st.title("📘 MkDocs Guide Agent")
st.caption(f"LangGraph agent · chat `{CHAT_MODEL}` · embeddings `{EMBED_MODEL}` · Chroma · screenshots `{IMAGE_MODEL}`")

with st.sidebar:
    st.subheader("Tools")
    st.markdown("- `search_mkdocs_docs`: RAG over the MkDocs user guide (+ screenshots)\n"
                "- `get_time`: current date and time")
    show_tools = st.toggle("Show tool calls", value=True)
    if st.button("New conversation"):
        st.session_state.clear()
        st.rerun()
    st.subheader("Try")
    examples = ["How do I add a page to the navigation?", "What's today's date?",
                "Give me the `copyright` line for my mkdocs.yml with the current year.",
                "How do I switch the mkdocs theme to dark mode?", "Hi, what can you help me with?"]
    for example in examples:
        if st.button(example, use_container_width=True):
            st.session_state.pending = example

if not index_ready():
    st.error("The vector database is empty. Run `python build_index.py` first.")
    st.stop()

st.session_state.setdefault("thread", str(uuid.uuid4()))
st.session_state.setdefault("history", [])

for item in st.session_state.history:
    if item["role"] == "user":
        st.chat_message("user").markdown(item["text"])
    else:
        show_turn(item, show_tools)

question = st.chat_input("Ask about MkDocs...") or st.session_state.pop("pending", None)
if question:
    st.chat_message("user").markdown(question)
    st.session_state.history.append({"role": "user", "text": question})
    with st.spinner("Thinking..."):
        try:
            messages = ask(get_agent(), question, thread=st.session_state.thread)
        except Exception as error:
            st.error(f"The model call failed: {error}")
            st.stop()
    turn = {"role": "assistant", "calls": [], "images": [], "answer": ""}
    for m in messages:
        if isinstance(m, AIMessage) and m.tool_calls:
            turn["calls"] += [{"tool": c["name"], "args": c["args"], "result": ""} for c in m.tool_calls]
        elif isinstance(m, ToolMessage):
            for call in turn["calls"]:
                if call["tool"] == m.name and not call["result"]:
                    call["result"] = text_of(m)
                    break
            if m.name == "search_mkdocs_docs" and m.artifact:
                turn["images"] += m.artifact.get("images", [])
        elif isinstance(m, AIMessage):
            turn["answer"] = text_of(m)
    st.session_state.history.append(turn)
    show_turn(turn, show_tools)
