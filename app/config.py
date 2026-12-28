"""Configuration for the 5D AI Design Coach."""

from __future__ import annotations

import json
import os
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
MODELS_JSON = APP_DIR / "models.json"

PROJECT_ID = os.environ.get("GOOGLE_CLOUD_PROJECT", "gemini-sprints26hyd-1320")
REGION = os.environ.get("GOOGLE_CLOUD_REGION", "asia-south1")
SECRET_NAME = os.environ.get("GEMINI_SECRET_NAME", "GEMINI_API_KEY")
FIRESTORE_COLLECTION = os.environ.get("FIRESTORE_COLLECTION", "runs")

ALLOWED_LANGUAGES = ("English", "Telugu", "Hindi")
MAX_IDEA_CHARS = 500
MAX_FEEDBACK_CHARS = 8000
RATE_LIMIT_MAX_RUNS = 5
RATE_LIMIT_WINDOW_S = 600  # 10 minutes
PASS_SCORE = 18
MAX_ATTEMPTS = 2
GEMINI_TIMEOUT_S = 60.0
FALLBACK_MODEL = os.environ.get("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite")
TRANSLATE_MODEL = os.environ.get("GEMINI_TRANSLATE_MODEL", "gemini-4-helium")


def load_model_names() -> dict[str, str]:
    """Load flash/pro model names from app/models.json, with env overrides."""
    defaults = {"flash": "gemini-4-helium", "pro": "gemini-4-helium"}
    if MODELS_JSON.exists():
        try:
            data = json.loads(MODELS_JSON.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                defaults["flash"] = str(data.get("flash") or defaults["flash"])
                defaults["pro"] = str(data.get("pro") or defaults["pro"])
        except Exception:
            pass
    return {
        "flash": os.environ.get("GEMINI_FLASH_MODEL", defaults["flash"]),
        "pro": os.environ.get("GEMINI_PRO_MODEL", defaults["pro"]),
    }


MODELS = load_model_names()
FLASH_MODEL = MODELS["flash"]
PRO_MODEL = MODELS["pro"]
