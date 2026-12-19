"""FastAPI application. Intended for trusted, local-only use."""
from __future__ import annotations

import logging
from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from . import __version__
from .core import MAX_TEXT_CHARS, make_result
from .media import EXTENSIONS, MAX_BYTES, MAX_SECONDS, MODELS, MediaError, transcribe

log = logging.getLogger(__name__)
STATIC = Path(__file__).parent / "static"
app = FastAPI(title="AI Video Summarizer", version=__version__, description="Local study notes from transcripts and media.")
# Defend localhost browser use from DNS rebinding. No CORS is enabled.
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "[::1]", "testserver"])
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.middleware("http")
async def browser_safety(request, call_next):
    # Block cross-origin browser writes (including form uploads) to the local app.
    if request.method not in ("GET", "HEAD", "OPTIONS"):
        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") != str(request.base_url).rstrip("/"):
            return JSONResponse(status_code=403, content={"detail": "Cross-origin requests are not allowed."})
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


class TranscriptRequest(BaseModel):
    transcript: str = Field(min_length=1, max_length=MAX_TEXT_CHARS)
    points: int = Field(default=6, ge=1, le=20)
    quiz_count: int = Field(default=4, ge=0, le=10)


@app.get("/", include_in_schema=False)
def homepage():
    return FileResponse(STATIC / "index.html")


@app.get("/api/health")
def health():
    return {"status": "ok", "version": __version__, "limits": {"bytes": MAX_BYTES, "seconds": MAX_SECONDS, "text_chars": MAX_TEXT_CHARS}}


@app.post("/api/summarize")
def summarize(request: TranscriptRequest):
    try:
        return make_result(request.transcript, points=request.points, quiz_count=request.quiz_count)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.post("/api/transcribe")
async def from_media(file: UploadFile = File(...), model: str = Form("tiny"), language: str = Form(""),
                     points: int = Form(6, ge=1, le=20), quiz_count: int = Form(4, ge=0, le=10)):
    try:
        suffix = Path(file.filename or "").suffix.lower()
        if suffix not in EXTENSIONS:
            raise HTTPException(status_code=415, detail="Unsupported audio or video format.")
        if model not in MODELS:
            raise HTTPException(status_code=400, detail="Select tiny, base or small.")
        with TemporaryDirectory(prefix="vidsum-") as directory:
            workspace = Path(directory)
            source = workspace / ("upload" + suffix)
            total = 0
            with source.open("wb") as target:
                while chunk := await file.read(1024 * 1024):
                    total += len(chunk)
                    if total > MAX_BYTES:
                        raise HTTPException(status_code=413, detail="Maximum upload size is 100 MB.")
                    target.write(chunk)
            return await run_in_threadpool(transcribe, source, workspace, model=model, language=language or None,
                                           points=points, quiz_count=quiz_count)
    except HTTPException:
        raise
    except (MediaError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        log.exception("Media processing failed")
        raise HTTPException(status_code=500, detail="Media processing failed; check local server logs.") from exc
    finally:
        await file.close()


def serve():
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)
