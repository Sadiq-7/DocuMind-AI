import re

from pdf_reader import read_pdf


def _normalize(text):
    return re.sub(r"\s+", " ", text).strip()


def _split_long_text(text, size):
    return [
        text[start:start + size]
        for start in range(0, len(text), size)
    ]


def _split_text(text, size):
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks = []
    current = ""

    for sentence in sentences:
        if len(sentence) > size:
            if current:
                chunks.append(current)
                current = ""
            chunks.extend(_split_long_text(sentence, size))
        elif len(current) + len(sentence) + 1 <= size:
            current = f"{current} {sentence}".strip()
        else:
            if current:
                chunks.append(current)
            current = sentence

    if current:
        chunks.append(current)
    return chunks


def _add_overlap(chunks, overlap):
    result = []
    for index, chunk in enumerate(chunks):
        if index > 0 and overlap > 0:
            prefix = chunks[index - 1][-overlap:].strip()
            if prefix and not chunk.startswith(prefix):
                chunk = f"{prefix} {chunk}"
        result.append(chunk)
    return result


def split_into_chunks(pages, size=1000, overlap=180):
    if size <= overlap:
        raise ValueError("Chunk size must be greater than overlap.")

    chunks = []
    for page in pages:
        text = _normalize(page["text"])
        if not text:
            continue
        page_chunks = _add_overlap(_split_text(text, size), overlap)
        chunks.extend(
            {"page": page["page"], "text": chunk}
            for chunk in page_chunks
        )
    return chunks

if __name__ == "__main__":
    chunks = split_into_chunks(read_pdf("sample.pdf"))
    print("Total chunks:", len(chunks))
    print(chunks[0])
    