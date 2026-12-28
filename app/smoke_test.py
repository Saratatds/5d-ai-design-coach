"""Smoke test for Playbook 1 (Step 14).

Checks:
1. Read GEMINI_API_KEY from Secret Manager into memory only (never printed).
2. List models with google-genai and pick newest Gemini Flash & Pro supporting generateContent.
3. Ask the Flash model for JSON {"hello": "<one word>"} and parse it.
4. Write, read back, and delete Firestore document runs/_smoke_test.

Saves selected model names to app/models.json for Playbook 2.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Iterable

from google import genai
from google.genai import types
from google.cloud import firestore
from google.cloud import secretmanager

PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT", "gemini-sprints26hyd-1320")
SECRET_NAME = os.environ.get("GEMINI_SECRET_NAME", "GEMINI_API_KEY")
MODELS_JSON_PATH = Path(__file__).with_name("models.json")


def read_gemini_key(project_id: str, secret_name: str) -> str:
    client = secretmanager.SecretManagerServiceClient()
    name = f"projects/{project_id}/secrets/{secret_name}/versions/latest"
    response = client.access_secret_version(request={"name": name})
    key = response.payload.data.decode("utf-8").strip()
    if not key:
        raise ValueError("Secret payload is empty")
    return key


def _model_version_key(model_name: str) -> tuple:
    """Sort key favoring higher numeric version and non-lite/non-tts/non-image standard text models."""
    short = model_name.removeprefix("models/")
    # Penalize specialized variants so we pick the main Flash / Pro text models
    penalties = ("image", "tts", "audio", "live", "embedding", "lite", "thinking", "exp")
    is_specialized = 1 if any(p in short for p in penalties) else 0
    is_preview = 1 if "preview" in short else 0
    nums = [int(n) for n in re.findall(r"\d+", short)]
    # Pad numeric parts so 2.5 > 2.0 and 202509 > 202501
    version_tuple = tuple(nums[:4])
    return (-is_specialized, version_tuple, -is_preview, short)


def pick_newest_models(models: Iterable) -> tuple[str, str]:
    flash_candidates: list[str] = []
    pro_candidates: list[str] = []

    for m in models:
        actions = getattr(m, "supported_actions", None) or []
        if "generateContent" not in actions:
            continue
        name = getattr(m, "name", "")
        short = name.removeprefix("models/")
        if not short.startswith("gemini-"):
            continue
        if "flash" in short:
            flash_candidates.append(short)
        elif "pro" in short:
            pro_candidates.append(short)

    if not flash_candidates:
        raise RuntimeError("No Gemini Flash model supporting generateContent found")
    if not pro_candidates:
        raise RuntimeError("No Gemini Pro model supporting generateContent found")

    best_flash = sorted(flash_candidates, key=_model_version_key, reverse=True)[0]
    best_pro = sorted(pro_candidates, key=_model_version_key, reverse=True)[0]
    return best_flash, best_pro


def main() -> int:
    all_ok = True
    api_key = None
    client = None
    flash_model = None
    pro_model = None

    # 1. Secret Manager
    try:
        api_key = read_gemini_key(PROJECT_ID, SECRET_NAME)
        print("PASS: Secret Manager read GEMINI_API_KEY into memory (value not shown)")
    except Exception as exc:
        all_ok = False
        print(f"FAIL: Secret Manager read GEMINI_API_KEY — {type(exc).__name__}: {exc}")

    # 2. List models & pick newest Flash + Pro
    if api_key:
        try:
            client = genai.Client(api_key=api_key)
            models = list(client.models.list())
            flash_model, pro_model = pick_newest_models(models)
            print(f"PASS: Models listed — flash={flash_model}, pro={pro_model}")
            MODELS_JSON_PATH.write_text(
                json.dumps({"flash": flash_model, "pro": pro_model}, indent=2) + "\n",
                encoding="utf-8",
            )
            print(f"PASS: Saved model names to {MODELS_JSON_PATH}")
        except Exception as exc:
            all_ok = False
            print(f"FAIL: List Gemini models — {type(exc).__name__}: {exc}")
    else:
        all_ok = False
        print("FAIL: List Gemini models — skipped because GEMINI_API_KEY was not loaded")

    # 3. Flash JSON generation test
    if client and flash_model:
        try:
            resp = client.models.generate_content(
                model=flash_model,
                contents='Return JSON with one key "hello" and a single-word string value.',
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                ),
            )
            parsed = json.loads(resp.text)
            if not isinstance(parsed, dict) or "hello" not in parsed:
                raise ValueError(f"Unexpected JSON structure: {parsed}")
            print(f"PASS: Flash JSON call parsed OK — {json.dumps(parsed)}")
        except Exception as exc:
            all_ok = False
            print(f"FAIL: Flash JSON call — {type(exc).__name__}: {exc}")
    else:
        all_ok = False
        print("FAIL: Flash JSON call — skipped because model/client was not ready")

    # Clear key reference from memory
    api_key = None

    # 4. Firestore write / read / delete
    try:
        db = firestore.Client(project=PROJECT_ID)
        doc_ref = db.collection("runs").document("_smoke_test")
        payload = {"status": "ok", "source": "smoke_test"}
        doc_ref.set(payload)
        snap = doc_ref.get()
        if not snap.exists or snap.to_dict() != payload:
            raise ValueError(f"Read-back mismatch: exists={snap.exists}, data={snap.to_dict()}")
        doc_ref.delete()
        print("PASS: Firestore write/read/delete runs/_smoke_test")
    except Exception as exc:
        all_ok = False
        print(f"FAIL: Firestore write/read/delete — {type(exc).__name__}: {exc}")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
