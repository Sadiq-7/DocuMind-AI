from fastapi.testclient import TestClient

import backend


client = TestClient(backend.app)


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_documents(monkeypatch):
    monkeypatch.setattr(
        backend,
        "list_document_records",
        lambda: [{"name": "guide.pdf", "chunk_count": 4}],
    )

    response = client.get("/documents")

    assert response.status_code == 200
    assert response.json() == [{"name": "guide.pdf", "chunk_count": 4}]


def test_upload_pdf(monkeypatch, tmp_path):
    saved = []
    monkeypatch.setattr(backend, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(backend, "add_pdf", lambda path: 3)
    monkeypatch.setattr(backend, "get_document_by_hash", lambda file_hash: None)
    monkeypatch.setattr(
        backend,
        "upsert_document",
        lambda name, count, file_hash: saved.append(
            (name, count, file_hash)
        ),
    )

    response = client.post(
        "/documents/upload",
        files={"file": ("guide.pdf", b"%PDF-1.4", "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json() == {
        "name": "guide.pdf",
        "chunk_count": 3,
        "duplicate": False,
    }
    assert (tmp_path / "guide.pdf").read_bytes() == b"%PDF-1.4"
    assert saved[0][:2] == ("guide.pdf", 3)
    assert len(saved[0][2]) == 64


def test_duplicate_upload(monkeypatch, tmp_path):
    monkeypatch.setattr(backend, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(
        backend,
        "get_document_by_hash",
        lambda file_hash: {"name": "guide.pdf", "chunk_count": 3},
    )

    response = client.post(
        "/documents/upload",
        files={"file": ("copy.pdf", b"%PDF-1.4", "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json() == {
        "name": "guide.pdf",
        "chunk_count": 3,
        "duplicate": True,
    }
    assert not (tmp_path / "copy.pdf").exists()


def test_delete_document(monkeypatch):
    deleted = []
    monkeypatch.setattr(backend, "delete_document", deleted.append)
    monkeypatch.setattr(backend, "delete_document_record", deleted.append)

    response = client.delete("/documents/guide.pdf")

    assert response.status_code == 200
    assert deleted == ["guide.pdf", "guide.pdf"]


def test_ask_and_chat_history(monkeypatch):
    saved = []
    monkeypatch.setattr(backend, "list_chat_history_records", lambda: [])
    monkeypatch.setattr(
        backend,
        "answer",
        lambda question, history, document_name: (
            "The answer.",
            [{"source": "guide.pdf", "page": 2, "text": "Context"}],
        ),
    )
    monkeypatch.setattr(
        backend,
        "save_chat_message",
        lambda role, text, sources: saved.append(
            {"role": role, "text": text, "sources": sources}
        ),
    )
    monkeypatch.setattr(
        backend, "list_chat_history_records", lambda: saved
    )

    ask_response = client.post(
        "/ask",
        json={"question": "What is it?", "document_name": "guide.pdf"},
    )
    history_response = client.get("/chat/history")

    assert ask_response.status_code == 200
    assert ask_response.json()["answer"] == "The answer."
    assert history_response.json()[0]["role"] == "user"
    assert history_response.json()[1]["role"] == "assistant"


def test_clear_chat_history(monkeypatch):
    cleared = []
    monkeypatch.setattr(
        backend, "clear_chat_history_records", lambda: cleared.append(True)
    )
    monkeypatch.setattr(backend, "list_chat_history_records", lambda: [])

    response = client.delete("/chat/history")

    assert response.status_code == 200
    assert client.get("/chat/history").json() == []


def test_ask_requires_a_question():
    response = client.post("/ask", json={"question": ""})

    assert response.status_code == 422
