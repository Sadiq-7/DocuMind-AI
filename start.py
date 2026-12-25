"""Start the DocuMind FastAPI backend and Streamlit frontend."""
import subprocess
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def run():
    backend = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "backend:app",
            "--host",
            "127.0.0.1",
            "--port",
            "8000",
        ],
        cwd=ROOT,
    )
    frontend = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.headless",
            "true",
            "--server.port",
            "8501",
        ],
        cwd=ROOT,
    )

    try:
        while True:
            if backend.poll() is not None:
                raise RuntimeError("FastAPI backend stopped unexpectedly.")
            if frontend.poll() is not None:
                raise RuntimeError("Streamlit frontend stopped unexpectedly.")
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nStopping DocuMind AI...")
    finally:
        for process in (frontend, backend):
            if process.poll() is None:
                process.terminate()
        for process in (frontend, backend):
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    run()
