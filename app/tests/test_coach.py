"""Unit tests for the 5D AI Design Coach (Gemini & Firestore mocked)."""

from __future__ import annotations

import asyncio
from typing import Any
from unittest.mock import patch

from fastapi.testclient import TestClient

from app import main as main_mod
from app.orchestrator import clamp_rubric, run_pipeline
from app.prompts import STAGES


def _fake_stage_output(stage_id: str) -> dict[str, Any]:
    if stage_id == "design":
        return {
            "components": [{"name": "App", "role": "UI"}, {"name": "Gemini", "role": "AI"}],
            "data_flow": ["App -> Gemini"],
            "model_choice": "Gemini Flash",
            "why": "Fast",
            "mermaid": 'flowchart LR\nA["App"] --> B["Gemini"]',
        }
    if stage_id == "develop":
        return {"stack": ["FastAPI"], "build_checklist": [{"step": 1, "task": "Build", "done_when": "Runs"}], "first_week_scope": "MVP"}
    if stage_id == "debug":
        return {"risks": [{"rank": 1, "pattern": "F05 Hallucinated advice", "where": "Gemini", "why_it_fails": "No grounding", "fix": "Cite sources", "severity": "high"}]}
    return {"users": ["Farmers"], "problem": "Crop advice", "success_metrics": [], "data_needed": [], "constraints": [], "open_questions": []}


def test_clamp_rubric_bounds():
    raw = {
        "scores": {"specific": 99, "consistent": -3, "buildable": 0, "honest": "bad", "clear": 4.6},
        "fix_hint": "Tighten scope.",
    }
    res = clamp_rubric(raw)
    assert res["scores"] == {"specific": 5, "consistent": 1, "buildable": 1, "honest": 1, "clear": 5}
    assert res["total"] == 13
    assert res["pass"] is False
    assert res["fix_hint"] == "Tighten scope."


def test_stage_reruns_once_below_18():
    def fake_ask(prompt: str, tier: str = "default"):
        if tier == "rubric":
            return {"scores": {"specific": 2, "consistent": 2, "buildable": 2, "honest": 2, "clear": 2}, "fix_hint": "More specific"}, "gemini-mock", False
        return _fake_stage_output("debug" if tier == "complex" else "define"), "gemini-mock", False

    async def collect():
        events = []
        async for ev in run_pipeline("A test idea", "English", ask_fn=fake_ask):
            events.append(ev)
        return events

    events = asyncio.run(collect())
    reruns = [e for e in events if e["event"] == "stage_rerun"]
    assert len(reruns) == len(STAGES)
    done = [e for e in events if e["event"] == "done"][0]["data"]["record"]
    assert done["overall_score"] == 10 * len(STAGES)
    for s in STAGES:
        assert done["stages"][s["id"]]["attempts"] == 2
        assert done["stages"][s["id"]]["rubric"]["pass"] is False


def test_record_shape_and_no_rerun_at_18():
    def fake_ask(prompt: str, tier: str = "default"):
        if tier == "rubric":
            return {"scores": {"specific": 4, "consistent": 4, "buildable": 4, "honest": 3, "clear": 3}, "fix_hint": "Good"}, "gemini-mock-pro", False
        return _fake_stage_output("debug" if tier == "complex" else "design"), "gemini-mock-flash", False

    async def collect():
        events = []
        async for ev in run_pipeline("A crop app", "Telugu", ask_fn=fake_ask):
            events.append(ev)
        return events

    events = asyncio.run(collect())
    assert [e for e in events if e["event"] == "stage_rerun"] == []
    rec = [e for e in events if e["event"] == "done"][0]["data"]["record"]
    for key in ("id", "idea", "lang", "created_at", "kind", "parent", "feedback", "stages", "overall_score", "duration_s", "model_versions"):
        assert key in rec
    assert rec["kind"] == "first run"
    assert rec["parent"] is None
    assert rec["lang"] == "Telugu"
    assert rec["overall_score"] == 18 * 5
    assert set(rec["stages"].keys()) == {"define", "design", "develop", "deploy", "debug"}


def test_api_input_limits_and_rate_limit():
    main_mod.reset_rate_limits()
    client = TestClient(main_mod.app)

    assert client.post("/api/coach", json={"idea": "   ", "lang": "English"}).status_code == 400
    assert client.post("/api/coach", json={"idea": "x" * 501, "lang": "English"}).status_code == 400
    assert client.post("/api/recheck", json={"run_id": "abc", "feedback": "y" * 8001}).status_code == 400

    async def fake_pipe(**kwargs):
        yield {"event": "done", "data": {"record": {"id": "r1", "idea": "ok", "lang": "English", "created_at": 1, "kind": "first run", "parent": None, "feedback": "", "stages": {}, "overall_score": 90, "duration_s": 1, "model_versions": {}}}}

    with patch.object(main_mod, "run_pipeline", side_effect=fake_pipe), patch.object(main_mod, "save_run"):
        for _ in range(5):
            assert client.post("/api/coach", json={"idea": "Valid idea", "lang": "English"}).status_code == 200
        assert client.post("/api/coach", json={"idea": "Valid idea", "lang": "English"}).status_code == 429


def test_recheck_loads_parent_from_store():
    main_mod.reset_rate_limits()
    client = TestClient(main_mod.app)

    parent_rec = {
        "id": "parent123",
        "idea": "Stored parent idea",
        "lang": "Hindi",
        "created_at": 1700000000000,
        "kind": "first run",
        "parent": None,
        "feedback": "old error",
        "stages": {},
        "overall_score": 95,
        "duration_s": 10,
        "model_versions": {},
    }
    captured: dict[str, Any] = {}

    async def fake_pipe(idea, lang, base=None, feedback=""):
        captured["idea"] = idea
        captured["lang"] = lang
        captured["base"] = base
        captured["feedback"] = feedback
        yield {"event": "done", "data": {"record": {"id": "child456", "idea": idea, "lang": lang, "created_at": 2, "kind": "re-check", "parent": base["id"], "feedback": feedback, "stages": {}, "overall_score": 100, "duration_s": 1, "model_versions": {}}}}

    with (
        patch.object(main_mod, "get_run", return_value=parent_rec) as mock_get,
        patch.object(main_mod, "run_pipeline", side_effect=fake_pipe),
        patch.object(main_mod, "save_run"),
    ):
        r = client.post("/api/recheck", json={"run_id": "parent123", "feedback": "500 error in logs"})
        assert r.status_code == 200
        mock_get.assert_called_once_with("parent123")
        assert captured["idea"] == "Stored parent idea"
        assert captured["lang"] == "Hindi"
        assert captured["base"]["id"] == "parent123"
        assert captured["feedback"] == "500 error in logs"

    with patch.object(main_mod, "get_run", return_value=None):
        assert client.post("/api/recheck", json={"run_id": "nope", "feedback": ""}).status_code == 404


def test_translate_endpoint_preserves_mermaid_and_severity():
    client = TestClient(main_mod.app)
    orig = {
        "id": "run1",
        "idea": "A crop app",
        "lang": "English",
        "created_at": 1,
        "kind": "first run",
        "parent": None,
        "feedback": "",
        "stages": {
            "design": {"output": {"why": "Fast", "mermaid": 'flowchart LR\nA["App"] --> B["AI"]'}, "rubric": {"scores": {}, "total": 20, "pass": True, "fix_hint": ""}, "attempts": 1, "ms": 10},
            "debug": {"output": {"risks": [{"rank": 1, "pattern": "F05", "where": "AI", "why_it_fails": "Guess", "fix": "Cite", "severity": "high"}]}, "rubric": {"scores": {}, "total": 20, "pass": True, "fix_hint": ""}, "attempts": 1, "ms": 10},
        },
        "overall_score": 40,
        "duration_s": 2,
        "model_versions": {"stages": "gemini-3.5-flash-lite", "debug_and_rubric": "gemini-3.5-flash"},
    }
    fake_translated = {
        "idea": "పంట యాప్",
        "stages": {
            "design": {"why": "వేగవంతమైనది", "mermaid": "BROKEN"},
            "debug": {"risks": [{"rank": 1, "pattern": "F05", "where": "AI", "why_it_fails": "ఊహ", "fix": "ఆధారాలు", "severity": "అధిక"}]},
        },
    }
    with (
        patch.object(main_mod, "get_run", return_value=orig),
        patch.object(main_mod, "translate_json", return_value=(fake_translated, "gemini-4-helium", False)),
    ):
        r = client.post("/api/translate", json={"run_id": "run1", "target_lang": "Telugu"})
        assert r.status_code == 200
        body = r.json()
        assert body["model"] == "gemini-4-helium"
        assert body["record"]["idea"] == "పంట యాప్"
        assert body["record"]["stages"]["design"]["output"]["mermaid"] == 'flowchart LR\nA["App"] --> B["AI"]'
        assert body["record"]["stages"]["debug"]["output"]["risks"][0]["severity"] == "high"
