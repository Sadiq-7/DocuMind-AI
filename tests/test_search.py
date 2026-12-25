import search


class FakeCollection:
    def __init__(self):
        self.query_where = None

    def get(self, include, where=None):
        return {
            "ids": ["a", "b"],
            "documents": [
                "The exact specific term appears here.",
                "An unrelated general passage.",
            ],
            "metadatas": [
                {"source": "guide.pdf", "page": 1},
                {"source": "guide.pdf", "page": 2},
            ],
        }

    def query(self, query_texts, n_results, include, where=None):
        self.query_where = where
        return {
            "ids": [["a", "b"]],
            "documents": [[
                "The exact specific term appears here.",
                "An unrelated general passage.",
            ]],
            "metadatas": [[
                {"source": "guide.pdf", "page": 1},
                {"source": "guide.pdf", "page": 2},
            ]],
            "distances": [[0.1, 1.5]],
        }


def test_hybrid_search_filters_by_document(monkeypatch):
    fake = FakeCollection()
    monkeypatch.setattr(search, "collection", fake)

    results = search.search(
        "specific term", top_k=1, document_name="guide.pdf"
    )

    assert fake.query_where == {"source": "guide.pdf"}
    assert results[0][1]["page"] == 1


def test_bm25_prefers_exact_terms():
    scores = search._bm25_scores(
        "specific term",
        [
            "The exact specific term appears here.",
            "An unrelated general passage.",
        ],
    )

    assert scores[0] > scores[1]
