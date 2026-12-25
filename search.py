"""Stores PDF chunks in ChromaDB and searches them by meaning."""
import os

import chromadb

from chunker import split_into_chunks
from pdf_reader import read_pdf

client = chromadb.PersistentClient(path="chroma_db")
collection = client.get_or_create_collection("documents")


def add_pdf(path):
    """Read, chunk and store one PDF. Returns the number of chunks."""
    name = os.path.basename(path)
    chunks = [c for c in split_into_chunks(read_pdf(path)) if c["text"].strip()]
    if not chunks:
        raise ValueError("No readable text found. It may be a scanned PDF.")

    collection.delete(where={"source": name})  # replace any older copy
    collection.upsert(
        ids=[f"{name}-{i}" for i in range(len(chunks))],
        documents=[c["text"] for c in chunks],
        metadatas=[{"source": name, "page": c["page"]} for c in chunks],
    )
    return len(chunks)


def search(question, top_k=6):
    """Return the closest chunks as a list of (text, details) pairs."""
    total = collection.count()
    if total == 0:
        return []
    results = collection.query(query_texts=[question], n_results=min(top_k, total))
    return list(zip(results["documents"][0], results["metadatas"][0]))


def list_documents():
    """Return {file name: number of chunks}."""
    counts = {}
    for item in collection.get(include=["metadatas"])["metadatas"]:
        counts[item["source"]] = counts.get(item["source"], 0) + 1
    return dict(sorted(counts.items()))


def delete_document(name):
    collection.delete(where={"source": name})
