from dotenv import load_dotenv
from google import genai
from google.genai import types
from search import add_pdf, search

load_dotenv()
client = genai.Client(
    http_options=types.HttpOptions(
        timeout=60_000,
        retry_options=types.HttpRetryOptions(attempts=2),
    )
)

def answer(question):
    context = ""
    for text, meta in search(question, top_k=6):
        context += f"[{meta['source']}, page {meta['page']}]\n{text}\n\n"

    prompt = f"""Answer using only the context below.
Include the important details, such as numbers, method names and steps.
Cite the file name and page number for your answer.
If the answer is not in the context, reply exactly:
I couldn't find this in your documents.

Context:
{context}
Question: {question}"""

    response = client.models.generate_content(
        model="gemini-3.5-flash-lite", contents=prompt
    )
    return response.text

if __name__ == "__main__":
    add_pdf("sample.pdf")
    print(answer(input("Ask a question: ")))