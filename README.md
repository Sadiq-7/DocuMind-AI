# DocuMind AI

DocuMind AI is a Windows-first RAG project that uploads PDF documents,
searches their text, and uses Google Gemini to produce answers with file and
page citations.

## What is implemented

- FastAPI backend with Pydantic request/response models
- Streamlit frontend that communicates with the backend through HTTP
- PDF upload, document list/delete, question answering, and chat history
- PostgreSQL document metadata and chat history through SQLAlchemy + pg8000
- ChromaDB vector storage
- Hybrid BM25 + vector retrieval with lightweight reranking
- Optional filtering by one document
- Page-aware chunking and source citations
- SHA-256 duplicate upload detection
- Focused pytest coverage for API, chunking, and search behavior

## Architecture

```mermaid
flowchart LR
    User[User] --> UI[Streamlit UI]
    UI -->|HTTP JSON / multipart| API[FastAPI backend]
    API -->|PDF text and chunks| RAG[PDF reader + chunker]
    RAG -->|embeddings| Chroma[(ChromaDB)]
    API -->|hybrid retrieval| Chroma
    API -->|question + context| Gemini[Google Gemini]
    API -->|metadata + chat| Postgres[(PostgreSQL)]
    Gemini -->|answer| API
    API -->|answer + sources| UI
```

## Data flow

```mermaid
sequenceDiagram
    participant U as User
    participant S as Streamlit
    participant F as FastAPI
    participant C as ChromaDB
    participant P as PostgreSQL
    participant G as Gemini

    U->>S: Upload PDF / ask question
    S->>F: HTTP request
    F->>P: Check hash / save metadata
    F->>C: Store or retrieve chunks
    F->>P: Load chat history
    F->>C: Hybrid BM25 + vector search
    F->>G: Generate answer from retrieved context
    G-->>F: Answer
    F->>P: Save user + assistant messages
    F-->>S: Answer + source passages
    S-->>U: Render answer and citations
```

## Requirements

- Windows 11
- Python 3.13
- PostgreSQL database
- Google Gemini API key
- Internet access for Gemini API calls

## Setup

Create and activate a virtual environment:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Create a `.env` file in this folder. It must contain:

```text
GEMINI_API_KEY=...
DATABASE_URL=postgresql+pg8000://...
```

The project intentionally uses `postgresql+pg8000`; no psycopg driver is
required. Never commit `.env`.

## Run

Start both services with one script:

```powershell
python start.py
```

Then open:

- Streamlit UI: `http://127.0.0.1:8501`
- FastAPI docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

Press `Ctrl+C` in the terminal to stop both processes.

## Tests

```powershell
python -m pytest tests -q
```

## Current limitations

- PDFs must contain extractable text; scanned/image-only PDFs are not OCR'd.
- Gemini is an external API, so answers depend on network/API availability.
- ChromaDB data is stored locally in `chroma_db`.
- Chat history is shared by the backend and is not tied to authenticated users.
- PDF files and generated local data are intentionally excluded by `.gitignore`.
- Answers can be incorrect; verify important claims against the cited pages.
- The project does not yet include a formal RAG quality evaluation.

## Project structure

- `app.py`: Streamlit interface
- `api_client.py`: HTTP client for Streamlit
- `backend.py`: FastAPI routes and Pydantic models
- `answer.py`: follow-up rewriting and Gemini answer generation
- `search.py`: hybrid BM25 + vector search and reranking
- `chunker.py`: sentence-aware chunking
- `pdf_reader.py`: PDF text extraction
- `database.py`: SQLAlchemy models and PostgreSQL repository helpers
- `start.py`: starts backend and frontend together
- `tests/`: API, chunking, and search tests
