from pdf_reader import read_pdf

def split_into_chunks(pages, size=800, overlap=150):
    chunks = []
    for page in pages:
        text = page["text"]
        for start in range(0, len(text), size - overlap):
            chunk_text = text[start:start + size]
            chunks.append({"page": page["page"], "text": chunk_text})
    return chunks

if __name__ == "__main__":
    chunks = split_into_chunks(read_pdf("sample.pdf"))
    print("Total chunks:", len(chunks))
    print(chunks[0])
    