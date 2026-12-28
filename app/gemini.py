"""Gemini API client wrapper using google-genai SDK.

Reads GEMINI_API_KEY from environment or Secret Manager (kept in memory only, never logged).
Supports JSON mode, retries with backoff on 429/5xx, 60s timeout, and model fallback.
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from typing import Any

from google import genai
from google.genai import types
from google.cloud import secretmanager

from app.config import (
    FALLBACK_MODEL,
    FLASH_MODEL,
    GEMINI_TIMEOUT_S,
    PRO_MODEL,
    PROJECT_ID,
    SECRET_NAME,
    TRANSLATE_MODEL,
)

_client_lock = threading.Lock()
_cached_client: genai.Client | None = None


def _get_api_key() -> str:
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key
    sm = secretmanager.SecretManagerServiceClient()
    name = f"projects/{PROJECT_ID}/secrets/{SECRET_NAME}/versions/latest"
    resp = sm.access_secret_version(request={"name": name})
    key = resp.payload.data.decode("utf-8").strip()
    if not key:
        raise RuntimeError("GEMINI_API_KEY secret is empty")
    return key


def get_client() -> genai.Client:
    global _cached_client
    with _client_lock:
        if _cached_client is None:
            key = _get_api_key()
            _cached_client = genai.Client(api_key=key)
            key = ""
        return _cached_client


def _strip_code_fence(text: str) -> str:
    t = (text or "").strip()
    t = re.sub(r"^```(?:json)?\s*", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s*```$", "", t)
    return t.strip()


def _parse_json_object(text: str) -> dict[str, Any]:
    cleaned = _strip_code_fence(text)
    data = json.loads(cleaned)
    if not isinstance(data, dict):
        raise ValueError(f"Expected JSON object, got {type(data).__name__}")
    return data


def _is_retryable_error(exc: Exception) -> bool:
    msg = str(exc)
    retry_tokens = (
        "429",
        "500",
        "502",
        "503",
        "504",
        "RESOURCE_EXHAUSTED",
        "UNAVAILABLE",
        "DEADLINE_EXCEEDED",
        "10054",
        "ConnectError",
        "RemoteProtocolError",
    )
    return any(tok in msg for tok in retry_tokens) or isinstance(
        exc, (TimeoutError, FuturesTimeoutError, ConnectionError)
    )


def _call_model_once(model: str, prompt: str, timeout_s: float) -> str:
    client = get_client()

    def _run() -> str:
        resp = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.4,
            ),
        )
        return resp.text or ""

    # Do not use `with ThreadPoolExecutor` — __exit__ waits for hung threads.
    pool = ThreadPoolExecutor(max_workers=1)
    fut = pool.submit(_run)
    try:
        return fut.result(timeout=timeout_s)
    finally:
        pool.shutdown(wait=False, cancel_futures=True)


def _call_model_with_retries(model: str, prompt: str, timeout_s: float) -> dict[str, Any]:
    last_exc: Exception | None = None
    json_retried = False
    backoffs = (2, 4)

    for attempt in range(3):
        try:
            raw_text = _call_model_once(model, prompt, timeout_s)
            try:
                return _parse_json_object(raw_text)
            except (json.JSONDecodeError, ValueError) as parse_exc:
                if not json_retried:
                    json_retried = True
                    raw_retry = _call_model_once(
                        model, prompt + "\n\nReturn only valid JSON.", timeout_s
                    )
                    return _parse_json_object(raw_retry)
                raise parse_exc
        except Exception as exc:
            last_exc = exc
            if attempt < len(backoffs) and _is_retryable_error(exc):
                time.sleep(backoffs[attempt])
                continue
            raise
    assert last_exc is not None
    raise last_exc


def ask_json(
    prompt: str, tier: str = "default", timeout_s: float = GEMINI_TIMEOUT_S
) -> tuple[dict[str, Any], str, bool]:
    """Call Gemini expecting a JSON object.

    Returns: (parsed_dict, model_used, fallback_used)
    - tier="default" uses FLASH_MODEL (falls back to FALLBACK_MODEL)
    - tier="complex" or "rubric" uses PRO_MODEL (falls back to FLASH_MODEL, then FALLBACK_MODEL)
    """
    use_pro = tier in ("complex", "rubric")
    candidates = (
        [PRO_MODEL, "gemini-3.5-flash", FLASH_MODEL, FALLBACK_MODEL, "gemini-3.1-flash-lite"]
        if use_pro
        else [FLASH_MODEL, FALLBACK_MODEL, "gemini-3.1-flash-lite"]
    )
    seen: set[str] = set()
    ordered = [m for m in candidates if m and not (m in seen or seen.add(m))]

    last_exc: Exception | None = None
    for idx, model in enumerate(ordered):
        try:
            data = _call_model_with_retries(model, prompt, timeout_s)
            return data, model, idx > 0
        except Exception as exc:
            last_exc = exc
            continue
    assert last_exc is not None
    raise last_exc


def translate_json(
    stages_output: dict[str, Any], target_lang: str, timeout_s: float = GEMINI_TIMEOUT_S
) -> tuple[dict[str, Any], str, bool]:
    """Translate learner-facing values inside stage outputs using TRANSLATE_MODEL (gemini-4-helium).

    Keeps JSON keys, Mermaid diagram code, and English severity labels intact.
    Returns: (translated_stages_output, model_used, fallback_used)
    """
    prompt = (
        f"Translate all learner-facing string VALUES in the JSON below into natural, simple {target_lang}. "
        "Keep ALL JSON keys in English. Keep any 'mermaid' diagram code, 'severity' values (high/medium/low), "
        "pattern IDs (e.g. F01-F15), acronyms (e.g. PJTSAU, API, SSE, IAM), and code/model names unchanged. "
        "Return valid JSON only with the exact same structure.\n\n"
        f"{json.dumps(stages_output, ensure_ascii=False)}"
    )
    candidates = [TRANSLATE_MODEL, FLASH_MODEL, FALLBACK_MODEL]
    seen: set[str] = set()
    ordered = [m for m in candidates if m and not (m in seen or seen.add(m))]

    last_exc: Exception | None = None
    for idx, model in enumerate(ordered):
        try:
            data = _call_model_with_retries(model, prompt, timeout_s)
            return data, model, idx > 0
        except Exception as exc:
            last_exc = exc
            continue
    assert last_exc is not None
    raise last_exc
