# Setup Report — 5D AI Design Coach

Log of Playbook 1 steps (`PLAYBOOK-1-SETUP.md`). No secrets are stored in this file.

## Configuration Summary (Workshop Account — Updated 2026-12-28)

| Setting | Value |
|---|---|
| Project ID | `gemini-sprints26hyd-1320` (*Gemini 4 Sprint Hyderabad-1320*) |
| Project Number | `259655562014` |
| Region | `asia-south1` (Mumbai) |
| Billing Account | `019339-F397EE-C0779D` (`billingEnabled: true`, workshop-provided) |
| Gemini Models (`app/models.json`) | `flash`: `gemini-3.5-flash-lite`, `pro`: `gemini-3.5-flash` |
| Runtime Service Account | `259655562014-compute@developer.gserviceaccount.com` *(lab restricts `setIamPolicy` on `coach-runner`)* |
| Firestore | `(default)`, `FIRESTORE_NATIVE`, `asia-south1` (`freeTier: true`) |
| Secret Name | `GEMINI_API_KEY` (version `1`, `enabled` in `gemini-sprints26hyd-1320`; verified read into memory, value never shown/saved) |
| Google Account | `devstar1320@gcplab.me` |

## Step Status (1–15)

| Step | Description | Status | Version / Resource | Time (IST) |
|---|---|---|---|---|
| 1 | Check the laptop | ✅ Done | Windows 11 Home Single Language (10.0.26200, Build 26200); winget v1.30.320; C: 23.83 GB free (213.66 GB used) | 2026-12-26 16:59 |
| 2 | Install Git | ⏭️ Skipped (already installed) | `git version 2.54.0.windows.1` | 2026-12-26 16:59 |
| 3 | Install Python 3.12 | ⏭️ Skipped (already installed) | `Python 3.12.10` (`py -3.12`) | 2026-12-26 16:59 |
| 4 | Install Node.js LTS | ⏭️ Skipped (already installed) | `v22.24.0` | 2026-12-26 16:59 |
| 5 | Install Google Cloud CLI | ✅ Done | `Google Cloud SDK 596.0.2` (direct installer) | 2026-12-26 17:14 |
| 6 | Sign in to Google Cloud | ✅ Done | `saratatds@gmail.com` (CLI + ADC credentials saved) | 2026-12-26 17:18 |
| 7 | Create project & check billing | ✅ Done | Project `fived-coach-7k3m`; `5D Coach Billing` (`01EBBB-1DB195-28C9D7`, `OPEN: True`, `billingEnabled: true`) | 2026-12-26 18:14 |
| 8 | Set default region | ✅ Done | `run/region = asia-south1` | 2026-12-26 17:34 |
| 9 | Enable APIs | ✅ Done | All 8 APIs enabled: `run`, `cloudbuild`, `artifactregistry`, `firestore`, `secretmanager`, `generativelanguage`, `logging`, `iam` | 2026-12-26 18:14 |
| 10 | Create Firestore database | ✅ Done | `(default)`, `FIRESTORE_NATIVE`, `asia-south1`, `freeTier: true` (`runs` collection verified) | 2026-12-26 17:37 |
| 11 | Create Gemini API key & store in Secret Manager | ✅ Done | Secret `GEMINI_API_KEY` version `1` (`enabled`; value never shown/saved) | 2026-12-26 18:19 |
| 12 | Create runtime service account & IAM | ✅ Done | `coach-runner@fived-coach-7k3m.iam.gserviceaccount.com` (`secretAccessor`, `datastore.user`, `logWriter`) + `saratatds@gmail.com` (`secretAccessor`) | 2026-12-26 17:37 |
| 13 | Create Python workspace | ✅ Done | `.venv` (Python 3.12), `requirements.txt` installed (`fastapi 0.168.5`, `uvicorn 0.58.0`, `google-genai 3.12.0`, `google-cloud-firestore 2.34.3`, `google-cloud-secret-manager 2.34.0`, `pydantic 2.14.4`, `pytest 9.2.0`, `httpx 0.29.0`), `.gitignore`, `git init` | 2026-12-26 17:39 |
| 14 | Smoke tests (`app/smoke_test.py`) | ⚠️ 3/4 passed | Secret Manager ✅, Models listed ✅ (`gemini-3.8-flash`, `gemini-2.5-pro`) saved to `app/models.json`, Firestore ✅. Flash JSON hit transient `503 UNAVAILABLE` / `WinError 10054` | 2026-12-26 18:22 |
| 15 | Test deploy to Cloud Run (`hello/`) | ✅ Done | `hello-check-00001-h87` deployed to `https://hello-check-74910002564.asia-south1.run.app` → `{"ok":true}` | 2026-12-26 18:28 |

## Notes & Follow-ups

- **API key rotation reminder:** If you haven't already, confirm that the earlier key accidentally pasted into chat was deleted in Google AI Studio (`https://aistudio.google.com/api-keys`).
- **Smoke test Flash JSON call:** `gemini-3.8-flash` temporarily returned `503 UNAVAILABLE` (high demand) and one retry hit a transient `WinError 10054`. Secret Manager, model listing (`app/models.json`), and Firestore all passed.
- **Test Cloud Run service:** `hello-check` is currently live as a test; recommended to delete it (`gcloud run services delete hello-check --region asia-south1 --project fived-coach-7k3m`).
- **PowerShell note:** Use `gcloud.cmd` (or restart/adjust PowerShell ExecutionPolicy) when calling `gcloud` from your own PowerShell window.

**Ready for Playbook 2.**
