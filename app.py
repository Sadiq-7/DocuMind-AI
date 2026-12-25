"""The DocuMind AI web interface."""
import os

import streamlit as st

from answer import answer
from search import add_pdf, delete_document, list_documents

st.set_page_config(page_title="DocuMind AI", page_icon="🧠", layout="wide")

st.markdown(
    """
    <style>
    .block-container {max-width: 980px; padding-top: 3.5rem;}
    .hero {
        padding: 1.8rem 2rem; border-radius: 18px; margin-bottom: 1.2rem;
        background: linear-gradient(120deg, #4f46e5, #7c3aed 55%, #0891b2);
    }
    .hero h1 {color: white; margin: 0; padding: 0; font-size: 2.3rem;}
    .hero p {color: #e0e7ff; margin: .4rem 0 0 0;}
    div[data-testid="stMetric"] {
        background: #161b2e; border: 1px solid #2b3352;
        border-radius: 14px; padding: .8rem 1rem;
    }
    .stButton button, .stDownloadButton button {border-radius: 10px;}
    </style>
    <div class="hero">
        <h1>🧠 DocuMind AI</h1>
        <p>Ask your documents anything. Get answers with file names and page numbers.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if "messages" not in st.session_state:
    st.session_state.messages = []


def show_sources(sources):
    if sources:
        with st.expander(f"📚 Passages searched ({len(sources)})"):
            for item in sources:
                st.markdown(f"**{item['source']}**, page {item['page']}")
                st.text(item["text"][:300] + "...")


# ---------- Sidebar ----------
with st.sidebar:
    st.header("📂 Documents")
    files = st.file_uploader("Upload PDFs", type="pdf", accept_multiple_files=True)

    if st.button("⚡ Process PDFs", type="primary", width="stretch"):
        if not files:
            st.warning("Choose at least one PDF first.")
        os.makedirs("uploads", exist_ok=True)
        for file in files or []:
            path = os.path.join("uploads", os.path.basename(file.name))
            try:
                with open(path, "wb") as out:
                    out.write(file.getbuffer())
                with st.spinner(f"Reading {file.name}..."):
                    count = add_pdf(path)
                st.success(f"{file.name}: {count} chunks ready")
            except Exception as error:
                st.error(f"Could not process {file.name}: {error}")

    documents = list_documents()
    st.subheader("Your library")
    if not documents:
        st.caption("No documents yet.")
    for name, count in documents.items():
        left, right = st.columns([5, 1])
        left.markdown(f"📄 {name}")
        left.caption(f"{count} chunks")
        if right.button("🗑️", key=f"delete-{name}", help=f"Remove {name}"):
            delete_document(name)
            st.rerun()

    st.divider()
    if st.button("🧹 Clear chat", width="stretch"):
        st.session_state.messages = []
        st.rerun()
    if st.session_state.messages:
        transcript = "\n\n".join(
            f"{m['role'].upper()}: {m['text']}" for m in st.session_state.messages
        )
        st.download_button(
            "⬇️ Download chat", transcript, "documind_chat.txt", width="stretch"
        )

# ---------- Main page ----------
first, second, third = st.columns(3)
first.metric("Documents", len(documents))
second.metric("Searchable chunks", sum(documents.values()))
third.metric(
    "Questions asked", sum(m["role"] == "user" for m in st.session_state.messages)
)

suggestion = None
if not documents:
    st.info("👈 Upload a PDF in the sidebar and click **Process PDFs** to begin.")
elif not st.session_state.messages:
    st.subheader("Try asking")
    ideas = [
        "Summarise my documents",
        "What are the key points?",
        "What limitations are mentioned?",
    ]
    for column, idea in zip(st.columns(3), ideas):
        if column.button(idea, width="stretch"):
            suggestion = idea

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["text"])
        show_sources(message.get("sources"))

typed = st.chat_input("Ask about your documents", disabled=not documents)
question = typed or suggestion

if question:
    st.chat_message("user").markdown(question)
    with st.chat_message("assistant"):
        try:
            with st.spinner("Searching your documents..."):
                reply, sources = answer(question, st.session_state.messages)
        except Exception as error:
            st.error(f"Something went wrong: {error}")
        else:
            st.session_state.messages.append({"role": "user", "text": question})
            st.session_state.messages.append(
                {"role": "assistant", "text": reply, "sources": sources}
            )
            st.rerun()
