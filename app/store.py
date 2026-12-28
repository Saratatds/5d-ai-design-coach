"""Firestore persistence for 5D AI Design Coach runs."""

from __future__ import annotations

import threading
from typing import Any

from google.cloud import firestore

from app.config import FIRESTORE_COLLECTION, PROJECT_ID

_lock = threading.Lock()
_db: firestore.Client | None = None


def get_db() -> firestore.Client:
    global _db
    with _lock:
        if _db is None:
            _db = firestore.Client(project=PROJECT_ID)
        return _db


def save_run(record: dict[str, Any]) -> None:
    run_id = str(record["id"])
    get_db().collection(FIRESTORE_COLLECTION).document(run_id).set(record)


def get_run(run_id: str) -> dict[str, Any] | None:
    snap = get_db().collection(FIRESTORE_COLLECTION).document(run_id).get()
    if not snap.exists:
        return None
    return snap.to_dict()


def list_runs(limit: int = 30) -> list[dict[str, Any]]:
    capped = max(1, min(int(limit), 100))
    docs = (
        get_db()
        .collection(FIRESTORE_COLLECTION)
        .order_by("created_at", direction=firestore.Query.DESCENDING)
        .limit(capped)
        .stream()
    )
    items: list[dict[str, Any]] = []
    for d in docs:
        if d.id.startswith("_"):
            continue
        data = d.to_dict()
        if data:
            items.append(data)
    return items
