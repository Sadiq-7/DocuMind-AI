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
    monkeypatch.setattr(backend, "upsert_document", lambda name, count: saved.append((name, count)))

    response = client.post(
        "/documents/upload",
        files={"file": ("guide.pdf", b"%PDF-1.4", "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json() == {"name": "guide.pdf", "chunk_count": 3}
    assert (tmp_path / "guide.pdf").read_bytes() == b"%PDF-1.4"
    assert saved == [("guide.pdf", 3)]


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
        lambda question, history: (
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

    ask_response = client.post("/ask", json={"question": "What is it?"})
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
