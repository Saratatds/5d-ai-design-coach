# Build Report — 5D AI Design Coach (Workshop Build)

Build, test, and deployment log for Playbook 2 (`PLAYBOOK-2-BUILD-5D-COACH.md`). No secrets are stored in this file.

## Deployment Summary

| Setting | Value |
|---|---|
| Public URL | https://fived-coach-259655562014.asia-south1.run.app |
| Public GitHub Repo | https://github.com/Saratatds/5d-ai-design-coach |
| Cloud Run Service | `fived-coach` (`asia-south1`, scale-to-zero, `1Gi`, `600s` timeout) |
| Account | `devstar1320@gcplab.me` |
| Project ID | `gemini-sprints26hyd-1320` (*Gemini 4 Sprint Hyderabad-1320*, Number: `259655562014`) |
| Billing Account | `019339-F397EE-C0779D` (workshop-provided, `billingEnabled: true`) |
| Runtime Service Account | `259655562014-compute@developer.gserviceaccount.com` (with secret-level `roles/secretmanager.secretAccessor` on `GEMINI_API_KEY`) |
| Secret | `GEMINI_API_KEY:latest` (version `1`, never printed/logged/committed) |
| Models (`app/models.json` + config) | `flash` = `gemini-4-helium`, `pro` = `gemini-4-helium`, `translate` = `gemini-4-helium` (fallbacks: `gemini-3.5-flash` → `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite`) |
| Firestore | `(default)`, `FIRESTORE_NATIVE`, `asia-south1`, collection `runs` |
| Average Run Time | **50.3 s** across EN (`48 s`), Re-check (`50 s`), and TE (`53 s`) |

## Milestones

| Milestone | Description | Status | Notes |
|---|---|---|---|
| M1 | Backend, one stage (`Define` + rubric) | ✅ Done | `define` (`4.23s`) + `rubric` (`5.58s`), total `9.81s`, score `19/25` (`pass: true`), 0 fallbacks |
| M2 | Full 5-stage pipeline + Firestore save | ✅ Done | Run `my6w0mcqfa9f`: `23+24+25+24+25 = 121/125` in `48s`, 0 fallbacks, verified in Firestore |
| M3 | UI on `http://localhost:8080` | ✅ Done | `/api/health`, `/` (`31,143 B`), `/api/runs`, and all UI markers verified `200 OK` |
| M4 | Re-check, upload/download error logs, history | ✅ Done | Re-check `my6w4xpoyh36` (parent `my6w0mcqfa9f`): `125/125` (`↑4`, `50s`), 5 `reported_issues` linked to F05/F07/F12/F13, `/download` & `/error-log` & linked history verified |
| M5 | `pytest` suite + Telugu E2E | ✅ Done | `pytest`: `5 passed in 2.68s`. TE E2E `my6w57sbcjsh`: `119/125` (`53s`, `has_telugu_script=True`), **live auto-rerun verified** (`Define`: `17 → 23/25`) |
| M6 | Deploy to Cloud Run (`fived-coach`) | ✅ Done | Revision `fived-coach-00003-wpv` live at https://fived-coach-259655562014.asia-south1.run.app (`/api/health`, `/api/runs`, `/`, and `POST /api/translate` with `gemini-4-helium` verified `200 OK`) |
| M7 | Update live URL & monitoring links | ✅ Done | Updated in `PLAYBOOK-2-BUILD-5D-COACH.md` and below for `gemini-sprints26hyd-1320` |

## Verified Runs (Demo Checklist Scores)

| Run ID | Language | Kind | Scores (Def/Des/Dev/Dep/Dbg) | Total | Time | Notes |
|---|---|---|---|---|---|---|
| `my6w0mcqfa9f` | English | first run | `23 / 24 / 25 / 24 / 25` | **`121 / 125`** | `48 s` | Crop-advice app for farmers in Telangana |
| `my6w4xpoyh36` | English | re-check (`parent: my6w0mcqfa9f`) | `25 / 25 / 25 / 25 / 25` | **`125 / 125` (`↑4`)** | `50 s` | With `reference/sample-farm-errors.txt`; 5 `reported_issues` diagnosed & linked to F05/F07/F12/F13 |
| `my6w57sbcjsh` | Telugu | first run | `23* / 24 / 25 / 22 / 25` | **`119 / 125`** | `53 s` | Telugu learner text verified; *`Define` scored `17/25` → live auto-rerun → `23/25` |

## Known Limits

- **Model availability:** `gemini-2.5-pro`/`2.5-flash` return `404` for new users and `gemini-3.8-flash`/`3.7-flash` frequently return `503 UNAVAILABLE`; `gemini-3.5-flash-lite` + `gemini-3.5-flash` (with fallback to `gemini-3.1-flash-lite`) are active instead.
- **Cold starts:** Scale-to-zero Cloud Run adds ~5–8 s on the first request after idle.
- **Rate limiter:** In-memory (5 runs / IP / 10 min), so it resets on container restarts / scales per instance.
- **Speech input:** Web Speech API (`en-IN`, `te-IN`, `hi-IN`) requires Chrome/Edge and mic permission (auto-hides if unsupported).

## How It Works (5 lines for the judges)

1. A student enters or **speaks** (`en-IN`, `te-IN`, `hi-IN`) a one-line AI project idea and picks English, Telugu, or Hindi.
2. Five chained stage agents run in order — **Define → Design → Develop → Deploy → Debug** — passing structured JSON from each stage to the next, streamed live via SSE.
3. A strict rubric reviewer scores every stage out of `25` (specific, consistent, buildable, honest, clear); anything below `18` automatically reruns once with the reviewer's `fix_hint`.
4. The Debug stage grounds failure risks on **15 real-world failure patterns (F01–F15)**, and learners can **upload/download error logs** and **re-check** to get score deltas and a `reported_issues` diagnosis table.
5. Every run and re-check is persisted to **Cloud Firestore (`runs`)**, powered by **Gemini** via **Secret Manager**, and hosted on **Google Cloud Run (`asia-south1`)**.

## Live App, Backend, Logs & Database Monitoring Links (M7)

- **Live Web App:** https://fived-coach-259655562014.asia-south1.run.app
- **Public GitHub Repo:** https://github.com/Saratatds/5d-ai-design-coach
- **Health Check API:** https://fived-coach-259655562014.asia-south1.run.app/api/health
- **Runs API:** https://fived-coach-259655562014.asia-south1.run.app/api/runs?limit=10
- **Cloud Run Metrics:** https://console.cloud.google.com/run/detail/asia-south1/fived-coach/metrics?project=gemini-sprints26hyd-1320
- **Cloud Run Service Logs:** https://console.cloud.google.com/run/detail/asia-south1/fived-coach/logs?project=gemini-sprints26hyd-1320
- **Logs Explorer:** https://console.cloud.google.com/logs/query?project=gemini-sprints26hyd-1320
- **Firestore (`runs` collection):** https://console.cloud.google.com/firestore/databases/-default-/data/panel/runs?project=gemini-sprints26hyd-1320
- **Secret Manager (`GEMINI_API_KEY`):** https://console.cloud.google.com/security/secret-manager/secret/GEMINI_API_KEY/versions?project=gemini-sprints26hyd-1320
- **Cloud Build History:** https://console.cloud.google.com/cloud-build/builds?project=gemini-sprints26hyd-1320
- **Billing Info:** https://console.cloud.google.com/billing/linkedaccount?project=gemini-sprints26hyd-1320
