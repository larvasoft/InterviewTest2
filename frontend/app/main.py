from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse


app = FastAPI(title="Simple Wallet Frontend", version="0.1.0")
INDEX_FILE = Path(__file__).with_name("index.html")


@app.get("/", response_class=FileResponse)
def home() -> FileResponse:
    return FileResponse(INDEX_FILE, media_type="text/html")
