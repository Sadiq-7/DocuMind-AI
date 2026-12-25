"""Small HTTP client used by the Streamlit frontend."""
import os

import httpx


API_URL = os.getenv("API_URL", "http://127.0.0.1:8000").rstrip("/")
client = httpx.Client(base_url=API_URL, timeout=120)


class ApiError(RuntimeError):
    pass


def _request(method, path, **kwargs):
    try:
        response = client.request(method, path, **kwargs)
    except httpx.RequestError as error:
        raise ApiError(
            "Cannot reach the DocuMind API. Start the backend and try again."
        ) from error

    if response.is_error:
        try:
            detail = response.json().get("detail")
        except (ValueError, AttributeError):
            detail = None
        raise ApiError(detail or f"API request failed ({response.status_code}).")
    return response


def health():
    return _request("GET", "/health").json()


def list_documents():
    return _request("GET", "/documents").json()


def upload_pdf(name, contents):
    return _request(
        "POST",
        "/documents/upload",
        files={"file": (name, contents, "application/pdf")},
    ).json()


def delete_document(name):
    return _request("DELETE", f"/documents/{name}").json()


def ask(question, document_name=None):
    return _request(
        "POST",
        "/ask",
        json={"question": question, "document_name": document_name},
    ).json()


def get_chat_history():
    return _request("GET", "/chat/history").json()


def clear_chat_history():
    return _request("DELETE", "/chat/history").json()
