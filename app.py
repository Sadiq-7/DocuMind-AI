"""The DocuMind AI web interface."""
import streamlit as st

import api_client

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
    try:
        st.session_state.messages = api_client.get_chat_history()
    except api_client.ApiError as error:
        st.session_state.messages = []
        st.session_state.api_error = str(error)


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
        for file in files or []:
            try:
                with st.spinner(f"Reading {file.name}..."):
                    result = api_client.upload_pdf(file.name, file.getvalue())
                count = result["chunk_count"]
                if result["duplicate"]:
                    st.info(
                        f"{file.name} is already stored as {result['name']} "
                        f"({count} chunks)."
                    )
                else:
                    st.success(f"{file.name}: {count} chunks ready")
            except api_client.ApiError as error:
                st.error(f"Could not process {file.name}: {error}")

    try:
        document_items = api_client.list_documents()
        documents = {
            item["name"]: item["chunk_count"] for item in document_items
        }
    except api_client.ApiError as error:
        documents = {}
        st.error(str(error))

    document_options = ["All documents", *documents.keys()]
    selected_document = st.selectbox(
        "Search in",
        document_options,
        help="Choose a document or search across the full library.",
    )

    st.subheader("Your library")
    if not documents:
        st.caption("No documents yet.")
    for name, count in documents.items():
        left, right = st.columns([5, 1])
        left.markdown(f"📄 {name}")
        left.caption(f"{count} chunks")
        if right.button("🗑️", key=f"delete-{name}", help=f"Remove {name}"):
            try:
                api_client.delete_document(name)
            except api_client.ApiError as error:
                st.error(str(error))
                st.stop()
            st.rerun()

    st.divider()
    if st.button("🧹 Clear chat", width="stretch"):
        try:
            api_client.clear_chat_history()
            st.session_state.messages = []
        except api_client.ApiError as error:
            st.error(str(error))
            st.stop()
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
                response = api_client.ask(
                    question,
                    document_name=(
                        None
                        if selected_document == "All documents"
                        else selected_document
                    ),
                )
        except api_client.ApiError as error:
            st.error(f"Something went wrong: {error}")
        else:
            st.session_state.messages = api_client.get_chat_history()
            st.rerun()
