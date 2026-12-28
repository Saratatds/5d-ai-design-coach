# Handoff Context — 5D AI Design Coach (Gemini 4 Sprints, Hyderabad)

No passwords, tokens, or API keys are stored in this file.

## 1. Workspace & Key Files

- **Workspace Path:** `D:\2026\workshops\5d-coach-antigravity`
- **Playbooks & Reports:**
  - `PLAYBOOK-1-SETUP.md` — Laptop & Google Cloud setup (already completed!)
  - `PLAYBOOK-2-BUILD-5D-COACH.md` — Build, test, deploy & M7 monitoring links (ready to run fresh!)
  - `SETUP_REPORT.md` — Live setup log (updated for the workshop account)
  - `CONTEXT.md` — This handoff file
- **Reference Assets:**
  - `reference/prototype.html` — **Spec / UI source of truth** for Playbook 2
  - `reference/sample-farm-errors.txt` — Demo error log for testing Re-check (M4)
- **Presentation (ready for judges):**
  - `5D-AI-Design-Coach-Gemini-Sprints.pptx` — **5 slides total** (original 3 slides + Slide 4 High-Level Architecture + Slide 5 Low-Level Google Cloud Architecture, matching `#131314` / `#1E1F20` / `Google Sans` theme, left-to-right flow)
- **Existing Local Setup (keep as-is):**
  - `.venv/` (Python `3.12.10` with `fastapi`, `uvicorn[standard]`, `google-genai`, `google-cloud-firestore`, `google-cloud-secret-manager`, `pydantic`, `pytest`, `httpx`, `python-pptx`)
  - `requirements.txt`, `.gitignore`, `.git/`
  - `app/models.json` — working verified models (see Section 4)
  - `app/smoke_test.py` — updated to default to `gemini-sprints26hyd-1320`
  - `hello/` — tiny FastAPI test app from Playbook 1

## 2. Active Google Cloud Account & Project (Ready to Use!)

| Setting | Value |
|---|---|
| Active Account (CLI + ADC) | `devstar1320@gcplab.me` (*Star Developer 1320*) |
| Project ID | `gemini-sprints26hyd-1320` (*Gemini 4 Sprint Hyderabad-1320*) |
| Project Number | `259655562014` |
| Region | `asia-south1` (Mumbai) |
| Billing Account | `019339-F397EE-C0779D` (`billingEnabled: true`, workshop-provided — ₹0 personal cost) |
| Enabled APIs (8/8) | `run`, `cloudbuild`, `artifactregistry`, `firestore`, `secretmanager`, `generativelanguage`, `logging`, `iam` |
| Firestore DB | `(default)`, `FIRESTORE_NATIVE`, `asia-south1`, `freeTier: true` — **verified write/read/delete** |
| Secret Manager | `GEMINI_API_KEY` (version `1`, `enabled`) — **verified readable via ADC** (never print/log/commit) |
| Service Accounts | `259655562014-compute@developer.gserviceaccount.com` (recommended for Cloud Run) + `coach-runner@gemini-sprints26hyd-1320.iam.gserviceaccount.com` created |

> **Important `gcplab.me` IAM note:** `devstar1320@gcplab.me` does **not** have `resourcemanager.projects.setIamPolicy` on `gemini-sprints26hyd-1320` (normal lab restriction). Therefore, when deploying **Playbook 2** to Cloud Run, use **`--service-account 259655562014-compute@developer.gserviceaccount.com`** (default compute SA, which already has Firestore, Secret Manager & Logging access) instead of `coach-runner`.

## 3. What Was Completed vs. Intentionally Cleaned Up

- **Playbook 1 (Setup): ✅ COMPLETE on `gemini-sprints26hyd-1320`**
  - Windows 11, Git `2.54.0`, Python `3.12.10` (`py -3.12`), Node `v22.24.0`, Google Cloud SDK `596.0.2`.
  - ToS accepted, all 8 APIs enabled, Firestore `(default)` created, `GEMINI_API_KEY` v1 stored & verified, `.venv` created.
  - Note: earlier practice deployment on personal account `saratatds@gmail.com` (`fived-coach-7k3m`) was completely cleaned up (both `hello-check` & `fived-coach` deleted, all 5 Firestore test runs deleted).
- **Playbook 2 (Build & Deploy): ⏳ READY TO RUN FRESH on `gemini-sprints26hyd-1320`**
  - All previous local Playbook 2 files (`app/main.py`, `orchestrator.py`, `prompts.py`, `gemini.py`, `store.py`, `config.py`, `static/`, `tests/`, `Dockerfile`, `.gcloudignore`, `BUILD_REPORT.md`) were intentionally deleted so Playbook 2 can be built cleanly from scratch for Monday's workshop.

## 4. Lessons Learned & Technical Gotchas (Save Time!)

1. **Gemini model availability (verified live):**
   - `gemini-2.5-pro` and `gemini-2.5-flash` return **`404 NOT_FOUND`** for new users.
   - `gemini-3.8-flash` and `gemini-3.7-flash` frequently return **`503 UNAVAILABLE`**.
   - **Working models saved in `app/models.json`:**
     - `flash`: **`gemini-3.5-flash-lite`** (fast, reliable for Define/Design/Develop/Deploy)
     - `pro`: **`gemini-3.5-flash`** (stronger model for Debug & rubric scoring)
     - Fallback: **`gemini-3.1-flash-lite`** (very fast ~1.6 s fallback on 429/503/network errors)
2. **ThreadPoolExecutor timeout bug:** Do **not** use `with ThreadPoolExecutor(max_workers=1) as pool:` for timeouts, because `__exit__` calls `shutdown(wait=True)` and hangs on a stuck call. Call `pool.shutdown(wait=False, cancel_futures=True)` in a `finally:` block.
3. **Windows PowerShell quirks:**
   - ExecutionPolicy blocks `gcloud.ps1` → always call **`gcloud.cmd`** (full path if needed: `C:\Users\Sarat\AppData\Local\Google\Cloud SDK\google-cloud-sdk\bin\gcloud.cmd`).
   - Playbook 1's PowerShell snippet had `PtrToStringAuth` (typo); the correct .NET method is **`PtrToStringAuto`**.
   - Add `.gcloudignore` excluding `.venv/`, `.git/`, `reference/`, `hello/`, `app/tests/`, `*.pptx`, `*.md` before `gcloud run deploy --source .`.
4. **User's must-have features for Playbook 2:**
   - **Voice / Speech buttons (prominent):** Web Speech API (`en-IN`, `te-IN`, `hi-IN`) on **both** the main **Speak idea** button and the re-check **Speak feedback** button.
   - **Error logs (upload & download):** **Upload log file** (`.txt/.log/.json/.csv`, last 80 lines, max 6,000 chars), **Download error log (`.txt`)**, **Download run (`.json`)**, and **Copy JSON**.
   - **Auto-improvement:** Below `18/25` reruns once automatically; plain re-check (empty box) improves using previous answers/scores from Firestore; re-check with error log adds `reported_issues` diagnosis linked to `F01–F15`.
5. **Cloud Console links pattern for `gemini-sprints26hyd-1320` (for M7):**
   - Cloud Run Metrics: `https://console.cloud.google.com/run/detail/asia-south1/fived-coach/metrics?project=gemini-sprints26hyd-1320`
   - Cloud Run Logs: `https://console.cloud.google.com/run/detail/asia-south1/fived-coach/logs?project=gemini-sprints26hyd-1320`
   - Logs Explorer: `https://console.cloud.google.com/logs/query?project=gemini-sprints26hyd-1320`
   - Firestore (`runs`): `https://console.cloud.google.com/firestore/databases/-default-/data/panel/runs?project=gemini-sprints26hyd-1320`
   - Secret Manager (`GEMINI_API_KEY`): `https://console.cloud.google.com/security/secret-manager/secret/GEMINI_API_KEY/versions?project=gemini-sprints26hyd-1320`
   - Cloud Build: `https://console.cloud.google.com/cloud-build/builds?project=gemini-sprints26hyd-1320`
   - Note: `PLAYBOOK-2-BUILD-5D-COACH.md` M7 currently shows old `fived-coach-7k3m` links; update those to `gemini-sprints26hyd-1320` + the new live Cloud Run URL after M6.
6. **Working rules:**
   - Never print, log, save, or ask for passwords or the Gemini API key.
   - Explain each step clearly, show commands, and wait for user OK before public deploys or anything that costs money.
   - Keep `BUILD_REPORT.md` updated after each milestone.
