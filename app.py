import os
import streamlit as st
from answer import answer
from search import add_pdf, list_documents, delete_document

st.title("📄 DocuMind AI")

if "messages" not in st.session_state:
    st.session_state.messages = []   # remembers the chat

with st.sidebar:
    files = st.file_uploader("Upload PDFs", type="pdf", accept_multiple_files=True)
    if st.button("Process PDFs") and files:
        os.makedirs("uploads", exist_ok=True)
        for file in files:
            path = os.path.join("uploads", file.name)
            with open(path, "wb") as out:
                out.write(file.getbuffer())
            try:
                with st.spinner("Reading " + file.name):
                    add_pdf(path)
                st.success(file.name + " is ready")
            except Exception as error:
                st.error(f"Could not process {file.name}: {error}")

    if st.button("Clear chat"):
        st.session_state.messages = []

    st.subheader("Your documents")
    for name in list_documents():
        if st.button("Delete " + name, key=name):
            delete_document(name)
            st.rerun()

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["text"])

question = st.chat_input("Ask about your documents")
if question:
    st.chat_message("user").markdown(question)
    try:
        with st.spinner("Thinking..."):
            reply = answer(question)
        st.chat_message("assistant").markdown(reply)
        st.session_state.messages.append({"role": "user", "text": question})
        st.session_state.messages.append({"role": "assistant", "text": reply})
    except Exception as error:
        st.error(f"Something went wrong: {error}")