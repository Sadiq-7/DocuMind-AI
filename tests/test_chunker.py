from chunker import split_into_chunks


def test_chunks_keep_page_numbers_and_sentence_boundaries():
    pages = [
        {
            "page": 4,
            "text": "First sentence. Second sentence. Third sentence.",
        }
    ]

    chunks = split_into_chunks(pages, size=30, overlap=5)

    assert chunks
    assert all(chunk["page"] == 4 for chunk in chunks)
    assert chunks[0]["text"].startswith("First sentence.")


def test_chunks_skip_empty_pages():
    chunks = split_into_chunks([{"page": 1, "text": "   "}])

    assert chunks == []
