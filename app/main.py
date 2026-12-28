"""FastAPI server for the 5D AI Design Coach."""

from __future__ import annotations

import json
import re
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, AsyncGenerator

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, StreamingResponse
from pydantic import BaseModel, Field

from app.config import (
    ALLOWED_LANGUAGES,
    FALLBACK_MODEL,
    FLASH_MODEL,
    MAX_FEEDBACK_CHARS,
    MAX_IDEA_CHARS,
    PRO_MODEL,
    PROJECT_ID,
    RATE_LIMIT_MAX_RUNS,
    RATE_LIMIT_WINDOW_S,
    REGION,
    TRANSLATE_MODEL,
)
from app.gemini import translate_json
from app.orchestrator import run_pipeline
from app.store import get_run, list_runs, save_run

STATIC_DIR = Path(__file__).resolve().parent / "static"
INDEX_HTML = STATIC_DIR / "index.html"

app = FastAPI(title="5D AI Design Coach", version="1.0.0")

# In-memory rate limiter: client IP -> deque of request timestamps
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def reset_rate_limits() -> None:
    """Clear in-memory rate limit buckets (used by tests)."""
    _rate_buckets.clear()


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _check_rate_limit(request: Request) -> None:
    now = time.time()
    ip = _client_ip(request)
    bucket = _rate_buckets[ip]
    cutoff = now - RATE_LIMIT_WINDOW_S
    while bucket and bucket[0] < cutoff:
        bucket.popleft()
    if len(bucket) >= RATE_LIMIT_MAX_RUNS:
        wait_min = max(1, int((bucket[0] + RATE_LIMIT_WINDOW_S - now) / 60) + 1)
        raise HTTPException(
            status_code=429,
            detail=f"Rate limit reached ({RATE_LIMIT_MAX_RUNS} runs per 10 minutes). Please wait ~{wait_min} min and try again.",
        )
    bucket.append(now)


def _format_sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"


def _safe_filename(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "idea").lower()).strip("-")[:40]
    return slug or "idea"


class CoachRequest(BaseModel):
    idea: str = Field(default="")
    lang: str = Field(default="English")


class RecheckRequest(BaseModel):
    run_id: str = Field(default="")
    feedback: str = Field(default="")


class TranslateRequest(BaseModel):
    run_id: str = Field(default="")
    target_lang: str = Field(default="English")


@app.get("/")
def serve_index() -> FileResponse:
    return FileResponse(INDEX_HTML, media_type="text/html")


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "ok": True,
        "project": PROJECT_ID,
        "region": REGION,
        "models": {
            "flash": FLASH_MODEL,
            "pro": PRO_MODEL,
            "fallback": FALLBACK_MODEL,
            "translate": TRANSLATE_MODEL,
        },
    }


@app.post("/api/coach")
async def api_coach(body: CoachRequest, request: Request) -> StreamingResponse:
    idea = (body.idea or "").strip()
    if not idea:
        raise HTTPException(status_code=400, detail="Please type an AI project idea first.")
    if len(idea) > MAX_IDEA_CHARS:
        raise HTTPException(
            status_code=400,
            detail=f"Idea is too long ({len(idea)} chars). Please keep it to {MAX_IDEA_CHARS} characters or fewer.",
        )
    lang = body.lang if body.lang in ALLOWED_LANGUAGES else "English"
    _check_rate_limit(request)

    async def event_stream() -> AsyncGenerator[str, None]:
        async for ev in run_pipeline(idea=idea, lang=lang):
            if ev["event"] == "done":
                rec = ev["data"]["record"]
                try:
                    save_run(rec)
                    ev["data"]["saved"] = True
                except Exception as exc:
                    ev["data"]["saved"] = False
                    ev["data"]["save_error"] = f"{type(exc).__name__}: {exc}"
            yield _format_sse(ev["event"], ev["data"])

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.post("/api/recheck")
async def api_recheck(body: RecheckRequest, request: Request) -> StreamingResponse:
    run_id = (body.run_id or "").strip()
    if not run_id:
        raise HTTPException(status_code=400, detail="Missing run_id for re-check.")
    feedback = (body.feedback or "").strip()
    if len(feedback) > MAX_FEEDBACK_CHARS:
        raise HTTPException(
            status_code=400,
            detail=f"Report / error log is too long ({len(feedback)} chars). Max is {MAX_FEEDBACK_CHARS} characters.",
        )

    parent = get_run(run_id)
    if not parent:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' was not found in the database.")

    _check_rate_limit(request)

    idea = str(parent.get("idea") or "").strip()
    lang = str(parent.get("lang") or "English")
    if lang not in ALLOWED_LANGUAGES:
        lang = "English"

    async def event_stream() -> AsyncGenerator[str, None]:
        async for ev in run_pipeline(idea=idea, lang=lang, base=parent, feedback=feedback):
            if ev["event"] == "done":
                rec = ev["data"]["record"]
                try:
                    save_run(rec)
                    ev["data"]["saved"] = True
                except Exception as exc:
                    ev["data"]["saved"] = False
                    ev["data"]["save_error"] = f"{type(exc).__name__}: {exc}"
            yield _format_sse(ev["event"], ev["data"])

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/runs")
def api_list_runs(limit: int = Query(default=30, ge=1, le=100)) -> dict[str, Any]:
    try:
        items = list_runs(limit=limit)
        return {"runs": items}
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Could not load run history: {type(exc).__name__}: {exc}")


@app.get("/api/runs/{run_id}")
def api_get_run(run_id: str) -> JSONResponse:
    rec = get_run(run_id)
    if not rec:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")
    return JSONResponse(rec)


@app.get("/api/runs/{run_id}/download")
def api_download_run(run_id: str) -> PlainTextResponse:
    rec = get_run(run_id)
    if not rec:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")
    filename = f"5d-run-{_safe_filename(str(rec.get('idea', '')))}-{run_id}.json"
    return PlainTextResponse(
        content=json.dumps(rec, indent=2, ensure_ascii=False),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/runs/{run_id}/error-log")
def api_download_error_log(run_id: str) -> PlainTextResponse:
    rec = get_run(run_id)
    if not rec:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")
    filename = f"5d-error-log-{_safe_filename(str(rec.get('idea', '')))}-{run_id}.txt"
    content = str(rec.get("feedback") or "").strip()
    if not content:
        content = f"# No error log or feedback was attached to run {run_id}.\n"
    return PlainTextResponse(
        content=content,
        media_type="text/plain; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/translate")
def api_translate(body: TranslateRequest) -> JSONResponse:
    run_id = (body.run_id or "").strip()
    target_lang = (body.target_lang or "").strip()
    if not run_id:
        raise HTTPException(status_code=400, detail="Missing run_id.")
    if target_lang not in ALLOWED_LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported language '{target_lang}'. Choose English, Telugu, or Hindi.",
        )

    rec = get_run(run_id)
    if not rec:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found.")

    stages = rec.get("stages") or {}
    payload_to_translate = {
        "idea": str(rec.get("idea") or ""),
        "stages": {sid: (sdata.get("output") or {}) for sid, sdata in stages.items()},
    }
    try:
        translated, model_used, fallback_used = translate_json(payload_to_translate, target_lang)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Translation failed: {type(exc).__name__}: {exc}")

    # Build translated copy in memory, preserving original mermaid & severity fields
    new_rec = json.loads(json.dumps(rec))
    new_rec["lang"] = target_lang
    if isinstance(translated.get("idea"), str) and translated["idea"].strip():
        new_rec["idea"] = translated["idea"].strip()
    t_stages = translated.get("stages") if isinstance(translated.get("stages"), dict) else {}
    for sid, sdata in (new_rec.get("stages") or {}).items():
        if sid in t_stages and isinstance(t_stages[sid], dict):
            orig_out = sdata.get("output") or {}
            new_out = t_stages[sid]
            if "mermaid" in orig_out:
                new_out["mermaid"] = orig_out["mermaid"]
            if sid == "debug" and isinstance(new_out.get("risks"), list) and isinstance(orig_out.get("risks"), list):
                for idx, risk in enumerate(new_out["risks"]):
                    if idx < len(orig_out["risks"]) and isinstance(risk, dict):
                        risk["severity"] = orig_out["risks"][idx].get("severity", risk.get("severity", ""))
            sdata["output"] = new_out

    mv = new_rec.get("model_versions") or {}
    mv["translate"] = model_used
    if fallback_used:
        mv["translate_fallback"] = True
    new_rec["model_versions"] = mv

    return JSONResponse({"record": new_rec, "model": model_used, "fallback_used": fallback_used})
