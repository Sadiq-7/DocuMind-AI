import os
import chromadb
from pdf_reader import read_pdf
from chunker import split_into_chunks

client = chromadb.PersistentClient(path="chroma_db")
collection = client.get_or_create_collection("documents")

def add_pdf(path):
    chunks = split_into_chunks(read_pdf(path))
    collection.upsert(
        ids=[f"{path}-{i}" for i in range(len(chunks))],
        documents=[c["text"] for c in chunks],
        metadatas=[{"source": os.path.basename(path), "page": c["page"]} for c in chunks],
    )

def search(question, top_k=3):
    results = collection.query(query_texts=[question], n_results=top_k)
    return list(zip(results["documents"][0], results["metadatas"][0]))

def list_documents():
    data = collection.get(include=["metadatas"])
    return sorted({item["source"] for item in data["metadatas"]})

def delete_document(name):
    collection.delete(where={"source": name})

if __name__ == "__main__":
    add_pdf("sample.pdf")
    question = input("Ask a question: ")
    for text, meta in search(question):
        print("\n---", meta["source"], "page", meta["page"], "---")
        print(text[:300]) 
        