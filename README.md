# 5D AI Design Coach

An interactive AI project-design coach built for **Gemini 4 Sprints** using **Gemini 4 Helium**, **FastAPI**, **Cloud Firestore**, **Secret Manager**, and **Google Cloud Run**.

- **Live App (Cloud Run):** https://fived-coach-74910002564.asia-south1.run.app
- **Health Check:** https://fived-coach-74910002564.asia-south1.run.app/api/health

## What It Does

Students or first-time builders enter (or **speak** in `en-IN`, `te-IN`, or `hi-IN`) a one-line AI project idea and choose **English**, **Telugu**, or **Hindi**.

Five chained AI stage agents run sequentially via live **Server-Sent Events (SSE)**:
1. **Define** — Target users, problem statement, success metrics, data needed, constraints, open questions
2. **Design** — Architecture components, data flow, model choice, and a left-to-right **Mermaid (`flowchart LR`)** system diagram
3. **Develop** — Tech stack, ordered build checklist (`done_when`), and 1-week MVP scope
4. **Deploy** — Cloud Run hosting plan, deployment steps, monitoring, and cost notes
5. **Debug** — Ranked failure risks grounded on **15 real-world AI failure patterns (`F01–F15`)**

### Self-Review Rubric (`/ 25` per stage, `/ 125` overall)
After every stage, a strict reviewer scores the output from `1–5` on **Specific**, **Consistent**, **Buildable**, **Honest**, and **Clear**:
- **`>= 18 / 25`:** Passes to the next stage.
- **`< 18 / 25`:** Automatically reruns the stage **once** using the reviewer's `fix_hint`.

### Re-check, Voice, Translation & Offline Reports
- **Re-check Everything:** Re-evaluates all 5 stages against the saved parent run in Firestore (either plain or with an uploaded `.txt/.log/.json/.csv` error log), showing score deltas (`↑` / `↓` / `=`) and a **`reported_issues`** root-cause table mapped to `F01–F15`.
- **Voice Input:** Browser Web Speech API (`🎤 Speak idea` & `🎤 Speak feedback`) for English, Telugu, and Hindi.
- **Instant Translation:** One-click report translation across English, Telugu, and Hindi via `POST /api/translate` (`gemini-4-helium`).
- **Export Anywhere:** Download a standalone offline **HTML report** (with embedded Mermaid SVG), **Save as PDF**, **Download SVG**, **Download JSON**, or **Download error log**.

## Tech Stack

- **LLM:** `gemini-4-helium` via `google-genai` SDK (automatic fallback chain: `gemini-3.5-flash` → `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite`)
- **Backend:** Python `3.12`, FastAPI, Uvicorn, Pydantic, SSE streaming
- **Frontend:** Vanilla HTML/CSS/JS, Mermaid `v10.9.1` (`securityLevel: "strict"`), Web Speech API
- **Google Cloud (`asia-south1`):** Cloud Run, Cloud Firestore (`runs` collection), Secret Manager (`GEMINI_API_KEY`), Cloud Build, Artifact Registry, Cloud Logging & Monitoring

## Local Quickstart

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\pip install -r requirements.txt
.\.venv\Scripts\python -m pytest -v app/tests/test_coach.py
.\.venv\Scripts\uvicorn app.main:app --reload --port 8080
```

Open `http://localhost:8080`.
