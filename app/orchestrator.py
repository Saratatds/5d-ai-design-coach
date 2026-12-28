"""Orchestrator running Define -> Design -> Develop -> Deploy -> Debug with rubric scoring."""

from __future__ import annotations

import asyncio
import random
import string
import time
from typing import Any, AsyncGenerator, Callable

from app.config import FLASH_MODEL, MAX_ATTEMPTS, PASS_SCORE, PRO_MODEL
from app.gemini import ask_json
from app.prompts import CRITERIA, STAGES, rubric_prompt, stage_prompt


def _make_run_id() -> str:
    ms = int(time.time() * 1000)
    chars = string.digits + string.ascii_lowercase
    b36 = ""
    n = ms
    while n > 0:
        n, r = divmod(n, 36)
        b36 = chars[r] + b36
    suffix = "".join(random.choice(chars) for _ in range(4))
    return f"{b36}{suffix}"


def clamp_rubric(raw: dict[str, Any]) -> dict[str, Any]:
    raw_scores = raw.get("scores") if isinstance(raw.get("scores"), dict) else {}
    scores: dict[str, int] = {}
    for key, _ in CRITERIA:
        try:
            val = int(round(float(raw_scores.get(key, 1))))
        except (TypeError, ValueError):
            val = 1
        scores[key] = max(1, min(5, val))
    total = sum(scores.values())
    return {
        "scores": scores,
        "total": total,
        "pass": total >= PASS_SCORE,
        "fix_hint": str(raw.get("fix_hint") or ""),
    }


def build_model_versions(fallback_events: list[dict[str, str]]) -> dict[str, Any]:
    info: dict[str, Any] = {
        "stages": FLASH_MODEL,
        "debug_and_rubric": PRO_MODEL,
    }
    if fallback_events:
        info["fallbacks"] = fallback_events
    return info


async def run_pipeline(
    idea: str,
    lang: str,
    base: dict[str, Any] | None = None,
    feedback: str = "",
    ask_fn: Callable[..., tuple[dict[str, Any], str, bool]] = ask_json,
) -> AsyncGenerator[dict[str, Any], None]:
    """Async generator yielding SSE event dicts for each step of the 5D pipeline."""
    t0 = time.time()
    prev: dict[str, Any] = {}
    stage_records: dict[str, Any] = {}
    fallbacks: list[dict[str, str]] = []

    for idx, stage in enumerate(STAGES):
        stage_id = stage["id"]
        stage_start = time.time()
        attempts = 0
        hint = ""
        output: dict[str, Any] = {}
        rubric: dict[str, Any] = {}
        earlier_names = [s["name"] for s in STAGES[:idx]]

        while True:
            attempts += 1
            yield {
                "event": "stage_rerun" if attempts > 1 else "stage_start",
                "data": {
                    "stage": stage_id,
                    "index": idx,
                    "name": stage["name"],
                    "attempt": attempts,
                    "earlier": earlier_names,
                    "hint": hint,
                },
            }

            try:
                sp = stage_prompt(stage, idea, lang, prev, hint=hint, base=base, feedback=feedback)
                output, model_used, fb_used = await asyncio.to_thread(ask_fn, sp, stage["tier"])
                if fb_used:
                    fallbacks.append({"stage": stage_id, "step": "answer", "from": PRO_MODEL, "to": model_used})

                yield {
                    "event": "stage_output",
                    "data": {
                        "stage": stage_id,
                        "index": idx,
                        "attempt": attempts,
                        "output": output,
                        "model": model_used,
                        "fallback_used": fb_used,
                    },
                }

                rp = rubric_prompt(stage, idea, prev, output, base=base, feedback=feedback)
                raw_rubric, r_model, r_fb = await asyncio.to_thread(ask_fn, rp, "rubric")
                if r_fb:
                    fallbacks.append({"stage": stage_id, "step": "rubric", "from": PRO_MODEL, "to": r_model})

                rubric = clamp_rubric(raw_rubric)
                elapsed_ms = int((time.time() - stage_start) * 1000)

                yield {
                    "event": "stage_scored",
                    "data": {
                        "stage": stage_id,
                        "index": idx,
                        "attempt": attempts,
                        "rubric": rubric,
                        "ms": elapsed_ms,
                        "model": r_model,
                        "fallback_used": r_fb,
                    },
                }

                if rubric["pass"] or attempts >= MAX_ATTEMPTS:
                    break
                hint = rubric["fix_hint"] or "Be more specific to the idea."

            except Exception as exc:
                yield {
                    "event": "error",
                    "data": {
                        "stage": stage_id,
                        "index": idx,
                        "message": f"{stage['name']} stage failed: {type(exc).__name__}: {exc}",
                    },
                }
                return

        ms = int((time.time() - stage_start) * 1000)
        stage_records[stage_id] = {
            "output": output,
            "rubric": rubric,
            "attempts": attempts,
            "ms": ms,
        }
        prev[stage_id] = output

    overall_score = sum(stage_records[s["id"]]["rubric"]["total"] for s in STAGES)
    record: dict[str, Any] = {
        "id": _make_run_id(),
        "idea": idea,
        "lang": lang,
        "created_at": int(time.time() * 1000),
        "kind": "re-check" if base else "first run",
        "parent": base.get("id") if base else None,
        "feedback": feedback or "",
        "stages": stage_records,
        "overall_score": overall_score,
        "duration_s": round(time.time() - t0),
        "model_versions": build_model_versions(fallbacks),
    }

    yield {"event": "done", "data": {"record": record}}
