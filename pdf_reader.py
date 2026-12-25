from pypdf import PdfReader

def read_pdf(path):
    reader = PdfReader(path)
    pages = []
    for number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append({"page": number, "text": text})
    return pages

if __name__ == "__main__":
    pages = read_pdf("sample.pdf")
    print("Total pages:", len(pages))
    print(pages[0]["text"][:300])