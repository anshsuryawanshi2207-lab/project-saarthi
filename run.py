"""One-command launcher:  python run.py   ->  http://localhost:8000"""
import os
import sys
import webbrowser
from pathlib import Path

try:
    from dotenv import load_dotenv  # optional
    load_dotenv(Path(__file__).parent / ".env")
except ImportError:
    pass

import uvicorn

if __name__ == "__main__":
    host = os.getenv("HOST", "127.0.0.1")
    port = int(os.getenv("PORT", "8000"))
    if "--no-browser" not in sys.argv and os.getenv("OPEN_BROWSER", "1") == "1":
        import threading
        threading.Timer(1.5, lambda: webbrowser.open(f"http://localhost:{port}")).start()
    uvicorn.run("backend.main:app", host=host, port=port, reload="--reload" in sys.argv)
