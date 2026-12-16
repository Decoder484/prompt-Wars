"""FastAPI application for EventForge AI."""
from __future__ import annotations
import json
from pathlib import Path
from typing import Any, Iterator
from fastapi import FastAPI, Header
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from agents import MODEL, EventRequest, RefineRequest, iter_plan_events, iter_refine_events, resolve_api_key

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
app = FastAPI(title="EventForge AI", description="Multi-agent event planning with deterministic verification.", version="2.1.0")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

def _sse_stream(events: Iterator[dict[str, Any]]) -> Iterator[str]:
    for event in events:
        yield f"data: {json.dumps(event, ensure_ascii=False, default=str)}\n\n"

def _collect(events: Iterator[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for event in events:
        if event.get("type") == "result": result = {k:v for k,v in event.items() if k!="type"}
        elif event.get("type") == "error": return {"error":event.get("error"),"log":event.get("log",[])}
    return result

@app.get("/", response_class=HTMLResponse)
def home() -> HTMLResponse:
    return HTMLResponse((STATIC_DIR / "index.html").read_text(encoding="utf-8"))

@app.get("/health")
def health() -> dict[str, Any]:
    return {"status":"ok","model":MODEL,"gemini_configured":resolve_api_key() is not None,"demo_mode_available":True}

@app.post("/plan")
def create_plan(ev: EventRequest, x_gemini_api_key: str | None = Header(default=None)) -> dict[str, Any]:
    return _collect(iter_plan_events(ev, resolve_api_key(x_gemini_api_key)))

@app.post("/plan/stream")
def stream_plan(ev: EventRequest, x_gemini_api_key: str | None = Header(default=None)) -> StreamingResponse:
    return StreamingResponse(_sse_stream(iter_plan_events(ev, resolve_api_key(x_gemini_api_key))), media_type="text/event-stream", headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

@app.post("/refine")
def refine(req: RefineRequest, x_gemini_api_key: str | None = Header(default=None)) -> dict[str, Any]:
    return _collect(iter_refine_events(req, resolve_api_key(x_gemini_api_key)))

@app.post("/refine/stream")
def stream_refine(req: RefineRequest, x_gemini_api_key: str | None = Header(default=None)) -> StreamingResponse:
    return StreamingResponse(_sse_stream(iter_refine_events(req, resolve_api_key(x_gemini_api_key))), media_type="text/event-stream", headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})
