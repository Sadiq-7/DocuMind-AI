from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(
    http_options=types.HttpOptions(
        timeout=30_000,  # milliseconds, so 30 seconds
        retry_options=types.HttpRetryOptions(attempts=1),  # try only once
    )
)

print("Sending to Gemini...", flush=True)
response = client.models.generate_content(
    model="gemini-3.5-flash-lite", contents="Say hello"
)
print(response.text)