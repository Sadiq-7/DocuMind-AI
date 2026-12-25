from fastapi.testclient import TestClient

import backend


client = TestClient(backend.app)


def setup_function():
    backend.chat_history.clear()


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_documents(monkeypatch):
    monkeypatch.setattr(
        backend, "list_documents", lambda: {"guide.pdf": 4}
    )

    response = client.get("/documents")

    assert response.status_code == 200
    assert response.json() == [{"name": "guide.pdf", "chunk_count": 4}]


def test_upload_pdf(monkeypatch, tmp_path):
    monkeypatch.setattr(backend, "UPLOAD_DIR", tmp_path)
    monkeypatch.setattr(backend, "add_pdf", lambda path: 3)

    response = client.post(
        "/documents/upload",
        files={"file": ("guide.pdf", b"%PDF-1.4", "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json() == {"name": "guide.pdf", "chunk_count": 3}
    assert (tmp_path / "guide.pdf").read_bytes() == b"%PDF-1.4"


def test_delete_document(monkeypatch):
    deleted = []
    monkeypatch.setattr(backend, "delete_document", deleted.append)

    response = client.delete("/documents/guide.pdf")

    assert response.status_code == 200
    assert deleted == ["guide.pdf"]


def test_ask_and_chat_history(monkeypatch):
    monkeypatch.setattr(
        backend,
        "answer",
        lambda question, history: (
            "The answer.",
            [{"source": "guide.pdf", "page": 2, "text": "Context"}],
        ),
    )

    ask_response = client.post("/ask", json={"question": "What is it?"})
    history_response = client.get("/chat/history")

    assert ask_response.status_code == 200
    assert ask_response.json()["answer"] == "The answer."
    assert history_response.json()[0]["role"] == "user"
    assert history_response.json()[1]["role"] == "assistant"


def test_clear_chat_history():
    backend.chat_history.append(
        backend.ChatMessage(role="user", text="Hello")
    )

    response = client.delete("/chat/history")

    assert response.status_code == 200
    assert client.get("/chat/history").json() == []


def test_ask_requires_a_question():
    response = client.post("/ask", json={"question": ""})

    assert response.status_code == 422
