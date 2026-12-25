"""FastAPI backend for DocuMind AI."""
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, UploadFile
from pydantic import BaseModel, Field

from answer import answer
from search import add_pdf, delete_document, list_documents


app = FastAPI(title="DocuMind AI API", version="1.0")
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


class AskResponse(BaseModel):
    answer: str
    sources: list[Source]


class DocumentItem(BaseModel):
    name: str
    chunk_count: int


class UploadResponse(BaseModel):
    name: str
    chunk_count: int


chat_history: list[ChatMessage] = []


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/documents", response_model=list[DocumentItem])
def get_documents():
    try:
        documents = list_documents()
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Could not list documents: {error}"
        ) from error
    return [
        DocumentItem(name=name, chunk_count=count)
        for name, count in documents.items()
    ]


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
        path.write_bytes(await file.read())
        count = add_pdf(str(path))
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Could not process {name}: {error}"
        ) from error
    finally:
        await file.close()

    return UploadResponse(name=name, chunk_count=count)


@app.delete("/documents/{name}")
def remove_document(name: str):
    try:
        delete_document(name)
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Could not delete {name}: {error}"
        ) from error
    return {"status": "deleted", "name": name}


@app.post("/ask", response_model=AskResponse)
def ask(request: AskRequest):
    history = [message.model_dump() for message in chat_history]
    try:
        reply, sources = answer(request.question, history)
    except Exception as error:
        raise HTTPException(
            status_code=500, detail=f"Could not answer: {error}"
        ) from error

    source_models = [Source(**source) for source in sources]
    chat_history.append(ChatMessage(role="user", text=request.question))
    chat_history.append(
        ChatMessage(role="assistant", text=reply, sources=source_models)
    )
    return AskResponse(answer=reply, sources=source_models)


@app.get("/chat/history", response_model=list[ChatMessage])
def get_chat_history():
    return chat_history


@app.delete("/chat/history")
def clear_chat_history():
    chat_history.clear()
    return {"status": "cleared"}
