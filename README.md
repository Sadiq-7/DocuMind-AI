# 🧠 DocuMind AI - Intelligent RAG Knowledge Assistant

Upload PDF documents and ask questions about them. Answers cite the file name and page number.

## Features
- Upload one or many PDFs
- Semantic search with ChromaDB and the all-MiniLM-L6-v2 embedding model
- Answers from Google Gemini based on retrieved passages
- Follow-up questions
- Document library with delete, chat history and chat download

## How it works
PDF -> text extraction -> chunking -> embeddings -> ChromaDB -> retrieval -> Gemini -> cited answer

## Run it on Windows
    py -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt

Create a `.env` file containing `GEMINI_API_KEY=your_key`, then:

    python -m streamlit run app.py

## Limitations
- Scanned (image only) PDFs are not supported
- Retrieved passages are sent to Google's Gemini API
- Chat history is lost when the page is refreshed
- Answers can be wrong, so check the cited pages

## Planned
FastAPI backend, PostgreSQL, hybrid search, reranking, RAG evaluation
