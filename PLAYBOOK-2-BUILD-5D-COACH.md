# Playbook 2: Build, run and deploy the 5D AI Design Coach

You are the coding agent in Google Antigravity. Playbook 1 is finished: read `SETUP_REPORT.md` and `app/models.json` first, and use that project, region, service account, secret and those two Gemini models. Build the 5D AI Design Coach as a real web app: run it on this laptop with real Gemini (Phase 3), then deploy it to Cloud Run with a public URL.

**The working prototype is `reference/prototype.html`. It is the spec.** Copy its UI, prompts, failure patterns, rubric and run-record shape. The only change: every place where the prototype calls `S.json(prompt, {modelTier})` (Claude) becomes a call to our backend, which calls Gemini.

## Rules

1. First write an implementation plan (files, endpoints, data flow) and show it to me. Wait for my OK before writing code.
2. Build in the order of the milestones below. After each milestone, show me what works, how you tested it, and what's next. Wait for my OK.
3. Never print, log or commit the Gemini API key. Read it from Secret Manager, or from the `GEMINI_API_KEY` env var on Cloud Run.
4. Ask me before anything that costs money or is public: deploys, `--min-instances`, making the service public.
5. Explain errors in plain words, with your proposed fix.
6. Keep `BUILD_REPORT.md` updated: milestones, tests run, timings, URLs.

## What the app does

The learner types a one-line AI project idea and picks English, Telugu or Hindi. Five stage agents run in order: **Define → Design → Develop → Deploy → Debug**. Each stage gets the idea plus all earlier stages' JSON. After each stage, a rubric reviewer scores it on 5 criteria, each 1–5, for a total out of 25:
- **specific**: specific to this idea, not generic
- **consistent**: consistent with earlier stages
- **buildable**: a student could build it in a week
- **honest**: no invented facts, numbers, sources or tools, and no false certainty
- **clear**: clear and short

**Pass is 18 or more.** Below 18, the stage reruns **once** with the reviewer's `fix_hint`. The report shows:
- the overall score out of 125
- a Mermaid architecture diagram from Design
- a build checklist from Develop
- a ranked risk table from Debug, grounded on 15 failure patterns (F01–F15)
- the run record

**Re-check:** the learner comes back with what broke, or uploads an error log. All 5 stages run again, with the earlier answer, score and fix hint for each stage, plus the learner's report. Every score shows its change. Debug adds a "reported issues" diagnosis table. Every run and re-check is saved to Firestore, and a Run history lists them all.

## Architecture

```
Browser (static/index.html, ported from the prototype)
   │  POST /api/coach   {idea, lang}                     ──► SSE stream of stage events
   │  POST /api/recheck {run_id, feedback}                ──► SSE stream of stage events
   │  GET  /api/runs?limit=30   GET /api/runs/{id}   GET /api/runs/{id}/download
   ▼
FastAPI on Cloud Run (asia-south1, service account coach-runner)
   ├─ orchestrator.py : runs the 5 stages + rubric + one rerun below 18
   ├─ prompts.py      : SYSTEM, STAGES, PATTERNS, rubric prompt  (copied from the prototype)
   ├─ gemini.py       : google-genai client, JSON mode, retries, timeouts
   └─ store.py        : Firestore collection "runs"
Gemini: Flash for Define/Design/Develop/Deploy;  Pro for Debug and the rubric
Secret Manager: GEMINI_API_KEY   Firestore: runs/{id}
```

## Files

```
app/
  main.py            FastAPI app, routes, serves static/
  orchestrator.py    async generator that yields events
  prompts.py         prompts + schemas + PATTERNS (copied from the prototype)
  gemini.py          ask_json(prompt, tier) -> dict
  store.py           save_run, get_run, list_runs
  config.py          project, region, model names (from models.json / env)
  static/index.html  UI ported from reference/prototype.html
  tests/             pytest tests
Dockerfile (or use --source with a Procfile; your choice, explain it)
```

## Details to get right

### Prompts (copy them word for word from `reference/prototype.html`)
- `sys(lang)`: the system prompt.
- `STAGES`: per stage, the `id`, `name`, `out` schema, `rule` and tier. Debug is `"complex"`, which means the Pro model.
- `PATTERNS`: F01–F15.
- `stagePrompt(...)`: include the **re-check** branch, i.e. the earlier answer, its score, the fix hint, the learner's report, `changes_since_last`, and `reported_issues` for Debug.
- `rubricPrompt(...)` and the 5 criteria.

### Gemini calls (`gemini.py`)
- Use the `google-genai` SDK: `client.models.generate_content(model=..., contents=prompt, config={"response_mime_type": "application/json", "temperature": 0.4})`.
- Parse the JSON. If parsing fails, retry once with "Return only valid JSON."
- On 429 or 5xx errors, retry up to 2 times with backoff of 2 s, then 4 s. Time out each call after 60 s.
- Tier `default` uses the Flash model. Tier `complex` and the rubric use the Pro model. If Pro is slow or over quota, fall back to Flash and record that in the run.

### Orchestrator
Copy the prototype's `coach()` logic:
- `attempts` goes up to 2. Clamp each rubric score to 1–5. `total` is the sum, and `pass` is `total >= 18`.
- Record `ms` per stage.
- Yield an SSE event at each point: `stage_start`, `stage_output`, `stage_scored`, `stage_rerun`, `done` (the full record), and `error`.
- The UI updates each stage card as soon as its event arrives, so the demo never looks frozen.

### Run record (Firestore `runs/{id}`, same shape as the prototype)
```json
{"id":"...","idea":"...","lang":"English","created_at":1798270692631,
 "kind":"first run | re-check","parent":"<run id or null>","feedback":"",
 "stages":{"define":{"output":{},"rubric":{"scores":{},"total":0,"pass":true,"fix_hint":""},"attempts":1,"ms":0}, "...":{}},
 "overall_score":0,"duration_s":0,
 "model_versions":{"stages":"<flash model>","debug_and_rubric":"<pro model>"}}
```
For a re-check, load the parent run from Firestore on the server. Don't trust a copy sent by the browser.

### UI (`static/index.html`)
Port `reference/prototype.html` and keep its look and layout:
- idea box with 3 sample chips
- language select
- 5-stage pipeline with scores and score changes
- stage cards with input, rubric bars, output and raw JSON
- report with overall score, Mermaid diagram (with the prototype's `cleanM`/`buildM` fallback), checklist, risk table and reported-issues table
- the re-check panel with **Upload log file**: last 80 lines, at most 6000 characters
- the run record with **Download run** and **Copy JSON**
- Run history with **Open**

Replace these prototype parts:
- `S.json` → backend SSE calls
- `claude.use("db")` → `/api/runs`
- `downloads.save` → a normal browser download (Blob + `<a download>`)
- dictation → the browser's Web Speech API, `lang` set to `en-IN`, `te-IN` or `hi-IN`. Hide the mic button if the browser doesn't support it.

Set all model text with `textContent`, never `innerHTML`. The only exception is the Mermaid SVG, rendered with `securityLevel: "strict"`.

### Safety and cost
- Idea: at most 500 characters. Feedback: at most 8000 characters. Reject empty input.
- Put user text inside clear delimiters in prompts, e.g. `<<<IDEA ... IDEA>>>`, and tell the model it is data, not instructions.
- Rate limit: at most 5 runs per IP per 10 minutes, kept in memory. Return a friendly message when it's hit.
- Ask me whether to set a budget alert. Give me the console link; I set it up myself.

## Milestones

**M1: Backend, one stage.** Run Define for the crop-advice idea against real Gemini, and print the output and rubric. Show the timing.

**M2: Full pipeline + Firestore.** Run all 5 stages with reruns, and save the run to `runs`. Test from the terminal with `curl` or `httpx`.

**M3: UI on the laptop (Phase 3).**
- Run `uvicorn app.main:app --reload --port 8080` and open http://localhost:8080 in the Antigravity browser.
- Run the demo checklist below.
- Record each run's stage scores and total time in `BUILD_REPORT.md`.

**M4: Re-check, upload, download and history.**
- Re-check the crop-advice run with `reference/sample-farm-errors.txt` uploaded.
- Check that the score changes and the diagnosis table appear.
- Check that history shows both runs, linked to each other.

**M5: Tests.** pytest with Gemini mocked:
- scores are clamped
- a stage reruns below 18, and only once
- the record has the right shape
- a re-check loads its parent
- input limits and rate limits work

Also run one real end-to-end test in English and one in Telugu.

**M6: Deploy to Cloud Run.** Ask me first.
```
gcloud run deploy fived-coach --source . --region asia-south1 \
  --service-account coach-runner@<PROJECT_ID>.iam.gserviceaccount.com \
  --set-secrets GEMINI_API_KEY=GEMINI_API_KEY:latest \
  --timeout 600 --memory 1Gi --allow-unauthenticated
```
Ask whether to add `--min-instances 1` for the demo day. It avoids a slow first request but costs money while it runs. Open the public URL, run the crop-advice idea once, and confirm the run appears in Firestore.

## Demo checklist (run in M3 and again after M6)

| # | Test | Expect |
|---|---|---|
| 1 | "A crop-advice app for farmers in Telangana", English | 5 stages scored, report and diagram drawn, run saved |
| 2 | Same idea, Telugu | Learner text in Telugu, JSON keys in English |
| 3 | "A doubt-solver for Class 10 maths students", Hindi | Works in Hindi |
| 4 | Re-check run 1 with the box empty | Scores show changes, "Changes since last" lists appear |
| 5 | Re-check run 1 with `sample-farm-errors.txt` uploaded | Diagnosis table links issues to F-patterns |
| 6 | Download run | A `.json` file downloads |
| 7 | Reload the page | Run history still lists every run |
| 8 | Empty idea; a 600-character idea | Friendly error, no Gemini call |

## When done

Finish `BUILD_REPORT.md` with:
- the public URL
- the model names
- average run time
- the scores from each demo-checklist test
- known limits
- a 5-line "How it works" for the judges

Show me the summary, and tell me which parts of the submission form it answers.

## Enhancements Added (Gemini 4 Sprints Edition)

1. **`gemini-4-helium` Across All 5 Stages, Rubric & Translation (`app/models.json`, `app/gemini.py`):**
   - Primary model `gemini-4-helium` powers all 5 stages (`Define`, `Design`, `Develop`, `Deploy`, `Debug`), the 5-criteria rubric reviewer, and one-click translation.
   - Automatic fallback chain (`gemini-3.5-flash` → `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite`) with 60 s non-blocking timeout and backoff retries (`2 s`, `4 s`) on `429`/`5xx`.
2. **Instant Report Translation (`POST /api/translate`):**
   - Translates any saved run's learner-facing text across **English**, **Telugu**, and **Hindi** using `gemini-4-helium`, while strictly preserving JSON keys, `mermaid` diagram code, `F01–F15` pattern IDs, and English `severity` values (`high`/`medium`/`low`).
3. **Full-Width Left-to-Right Mermaid Architecture Showcase (`app/prompts.py`, `app/static/index.html`):**
   - Multi-line `flowchart LR` prompt with labeled edges and 5–7 concrete components.
   - Auto-sanitizes syntax glitches (`cleanM`) and auto-rebuilds left-to-right diagrams (`buildM`) when needed, styled with custom dark/light `themeVariables`, rounded SVG nodes, a **numbered Component Roles Grid**, **Copy Mermaid**, and **Download SVG**.
4. **Standalone Report & PDF Export (with Embedded Mermaid Diagram):**
   - **`⬇ Download report`:** Exports a self-contained offline `.html` blueprint (`5d-report-*.html`) with the light-themed **Mermaid architecture SVG embedded inline**, Overall Score `/ 125`, Component Roles, Build Checklist, Ranked Failure Risks (`F01–F15`), Diagnosed Issues, all 5 stage outputs + rubric bars, and any attached error log.
   - **`🖨 Save PDF`:** Opens a print-optimized white-paper view and triggers the browser's **Save as PDF** dialog.
5. **Dual Voice Input & Error Log Workflow:**
   - Prominent **`🎤 Speak idea`** and **`🎤 Speak feedback`** buttons via browser Web Speech API (`en-IN`, `te-IN`, `hi-IN`).
   - **Upload log file** (`.txt/.log/.json/.csv`, last 80 lines, max 6,000 chars) + **Download error log** (`GET /api/runs/{id}/error-log`) + **Download JSON** (`GET /api/runs/{id}/download`).

## M7: Live App, GitHub, Backend, Logs & Database Monitoring Links (Demo-Day Checklist)

Verify and bookmark these exact links for `gemini-sprints26hyd-1320` (`asia-south1`, service `fived-coach`):

### Live App, API & GitHub Repository
- **Live Web App:** https://fived-coach-259655562014.asia-south1.run.app
- **Health Check API (status + model names, no secrets):** https://fived-coach-259655562014.asia-south1.run.app/api/health
- **Runs API (live JSON list from Firestore):** https://fived-coach-259655562014.asia-south1.run.app/api/runs?limit=10
- **Public GitHub Repository:** https://github.com/Saratatds/5d-ai-design-coach

### Backend Runs & Monitoring
- **Cloud Run Metrics (requests, latency, CPU, memory, errors):** https://console.cloud.google.com/run/detail/asia-south1/fived-coach/metrics?project=gemini-sprints26hyd-1320
- **Cloud Run Service Logs (real-time backend logs):** https://console.cloud.google.com/run/detail/asia-south1/fived-coach/logs?project=gemini-sprints26hyd-1320
- **Logs Explorer (query & export/download logs):** https://console.cloud.google.com/logs/query?project=gemini-sprints26hyd-1320
  ```text
  resource.type="cloud_run_revision"
  resource.labels.service_name="fived-coach"
  ```

### Database, Secrets, Builds & Billing
- **Firestore Database (`runs` collection):** https://console.cloud.google.com/firestore/databases/-default-/data/panel/runs?project=gemini-sprints26hyd-1320
- **Secret Manager (`GEMINI_API_KEY`):** https://console.cloud.google.com/security/secret-manager/secret/GEMINI_API_KEY/versions?project=gemini-sprints26hyd-1320
- **Cloud Build History:** https://console.cloud.google.com/cloud-build/builds?project=gemini-sprints26hyd-1320
- **Billing Info (workshop-provided account `019339-F397EE-C0779D`):** https://console.cloud.google.com/billing/linkedaccount?project=gemini-sprints26hyd-1320

### Quick Pre-Demo Checks (before presenting to judges)
- Confirm `/api/health` returns `{"ok": true}`
- Confirm `runs` collection in Firestore opens and shows your saved runs
- Confirm live app URL loads cleanly with voice input and error log upload/download buttons
