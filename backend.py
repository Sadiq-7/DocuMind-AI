"""FastAPI backend for DocuMind AI."""
import hashlib
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from answer import answer
from database import (
    clear_chat_history_records,
    delete_document_record,
    get_document_by_hash,
    init_db,
    list_chat_history_records,
    list_document_records,
    save_chat_message,
    upsert_document,
)
from search import add_pdf, delete_document


@asynccontextmanager
async def lifespan(_app):
    init_db()
    yield


app = FastAPI(title="DocuMind AI API", version="1.0", lifespan=lifespan)
UPLOAD_DIR = Path("uploads")


class Source(BaseModel):
    source: str
    page: int
    text: str


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    text: str
    sources: list[Source] = Field(default_factory=list)


class AskRequest(BaseModel):
    question: str = Field(min_length=1)
    document_name: str | None = None


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]


class DocumentItem(BaseModel):
    name: str
    chunk_count: int


class UploadResponse(BaseModel):
    name: str
    chunk_count: int
    duplicate: bool


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/documents", response_model=list[DocumentItem])
def get_documents():
    try:
        documents = list_document_records()
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Could not list documents: {error}"
        ) from error
    return [DocumentItem(**document) for document in documents]


@app.post("/documents/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    if not file.filename:
        raise HTTPException(status_code=400, detail="A PDF file is required.")

    name = Path(file.filename).name
    if not name.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = UPLOAD_DIR / name
    try:
        contents = await file.read()
        file_hash = hashlib.sha256(contents).hexdigest()
        existing = get_document_by_hash(file_hash)
        if existing:
            return UploadResponse(**existing, duplicate=True)

        path.write_bytes(contents)
        count = add_pdf(str(path))
        upsert_document(name, count, file_hash)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Could not process {name}: {error}"
        ) from error
    finally:
        await file.close()

    return UploadResponse(name=name, chunk_count=count, duplicate=False)


@app.delete("/documents/{name}")
def remove_document(name: str):
    try:
        delete_document(name)
        delete_document_record(name)
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Could not delete {name}: {error}"
        ) from error
    return {"status": "deleted", "name": name}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    try:
        history = list_chat_history_records()
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Could not load chat history: {error}"
        ) from error

    try:
        reply, sources = answer(
            request.question,
            history,
            document_name=request.document_name,
        )
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Could not answer: {error}"
        ) from error

    source_models = [Source(**source) for source in sources]
    try:
        save_chat_message("user", request.question, [])
        save_chat_message(
            "assistant",
            reply,
            [source.model_dump() for source in source_models],
        )
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Could not save chat history: {error}"
        ) from error
    return AskResponse(answer=reply, sources=source_models)


@app.get("/chat/history", response_model=list[ChatMessage])
def get_chat_history():
    try:
        return list_chat_history_records()
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Could not load chat history: {error}"
        ) from error


@app.delete("/chat/history")
def clear_chat_history():
    try:
        clear_chat_history_records()
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Could not clear chat history: {error}"
        ) from error
    return {"status": "cleared"}
