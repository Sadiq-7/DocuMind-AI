"""Hybrid BM25 + vector search over ChromaDB."""
import math
import re
from collections import Counter
from difflib import SequenceMatcher

import chromadb

from chunker import split_into_chunks
from pdf_reader import read_pdf


client = chromadb.PersistentClient(path="chroma_db")
collection = client.get_or_create_collection("documents")


def _tokens(text):
    return re.findall(r"[a-z0-9]+", text.lower())


def _bm25_scores(query, documents):
    query_terms = _tokens(query)
    tokenized = [_tokens(text) for text in documents]
    average_length = sum(map(len, tokenized)) / max(len(tokenized), 1)
    document_frequency = Counter(
        term for terms in tokenized for term in set(terms)
    )
    scores = []

    for terms in tokenized:
        frequencies = Counter(terms)
        length_ratio = len(terms) / max(average_length, 1)
        score = 0.0
        for term in query_terms:
            frequency = frequencies.get(term, 0)
            if not frequency:
                continue
            document_count = document_frequency.get(term, 0)
            inverse_frequency = math.log(
                1 + (len(documents) - document_count + 0.5)
                / (document_count + 0.5)
            )
            score += inverse_frequency * (
                frequency * 2.2 / (frequency + 1.2 * (0.25 + 0.75 * length_ratio))
            )
        scores.append(score)
    return scores


def _normalize(values):
    maximum = max(values, default=0.0)
    if maximum == 0:
        return [0.0 for _ in values]
    return [value / maximum for value in values]


def _rerank(query, candidates):
    query_terms = set(_tokens(query))
    for candidate in candidates:
        text_terms = set(_tokens(candidate["text"]))
        coverage = (
            len(query_terms & text_terms) / len(query_terms)
            if query_terms
            else 0.0
        )
        phrase_score = SequenceMatcher(
            None, query.lower(), candidate["text"].lower()
        ).ratio()
        candidate["score"] = (
            0.80 * candidate["hybrid_score"]
            + 0.15 * coverage
            + 0.05 * phrase_score
        )
    return sorted(candidates, key=lambda item: item["score"], reverse=True)


def add_pdf(path):
    """Read, chunk and store one PDF. Returns the number of chunks."""
    import os

    name = os.path.basename(path)
    chunks = [c for c in split_into_chunks(read_pdf(path)) if c["text"].strip()]
    if not chunks:
        raise ValueError("No readable text found. It may be a scanned PDF.")

    collection.delete(where={"source": name})
    collection.upsert(
        ids=[f"{name}-{i}" for i in range(len(chunks))],
        documents=[c["text"] for c in chunks],
        metadatas=[{"source": name, "page": c["page"]} for c in chunks],
    )
    return len(chunks)


def search(question, top_k=6, document_name=None):
    """Return hybrid BM25 + vector passages, reranked for relevance."""
    where = {"source": document_name} if document_name else None
    get_arguments = {"include": ["documents", "metadatas"]}
    if where:
        get_arguments["where"] = where
    stored = collection.get(**get_arguments)
    documents = stored.get("documents") or []
    metadatas = stored.get("metadatas") or []
    ids = stored.get("ids") or []
    if not documents:
        return []

    query_arguments = {
        "query_texts": [question],
        "n_results": min(top_k * 3, len(documents)),
        "include": ["documents", "metadatas", "distances"],
    }
    if where:
        query_arguments["where"] = where
    vector_results = collection.query(**query_arguments)

    vector_ids = vector_results.get("ids", [[]])[0]
    vector_documents = vector_results.get("documents", [[]])[0]
    vector_metadatas = vector_results.get("metadatas", [[]])[0]
    vector_distances = vector_results.get("distances", [[]])[0]
    vector_scores = [1 / (1 + distance) for distance in vector_distances]

    bm25_scores = _bm25_scores(question, documents)
    normalized_bm25 = _normalize(bm25_scores)
    normalized_vectors = _normalize(vector_scores)
    bm25_by_id = dict(zip(ids, normalized_bm25))
    vector_by_id = dict(zip(vector_ids, normalized_vectors))

    candidates = []
    for index, document in enumerate(documents):
        candidate_id = ids[index]
        candidates.append(
            {
                "id": candidate_id,
                "text": document,
                "metadata": metadatas[index],
                "hybrid_score": (
                    0.55 * vector_by_id.get(candidate_id, 0.0)
                    + 0.45 * bm25_by_id.get(candidate_id, 0.0)
                ),
            }
        )

    reranked = _rerank(question, candidates)
    return [
        (item["text"], item["metadata"])
        for item in reranked[:top_k]
    ]


def list_documents():
    """Return {file name: number of chunks}."""
    counts = {}
    for item in collection.get(include=["metadatas"])["metadatas"]:
        counts[item["source"]] = counts.get(item["source"], 0) + 1
    return dict(sorted(counts.items()))


def delete_document(name):
    collection.delete(where={"source": name})
