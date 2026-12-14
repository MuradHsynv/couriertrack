from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

web_router = APIRouter(tags=["web-ui"])
INDEX_HTML = Path(__file__).with_name("index.html")


@web_router.get("/", response_class=HTMLResponse)
def serve_frontend() -> str:
    return INDEX_HTML.read_text(encoding="utf-8")
