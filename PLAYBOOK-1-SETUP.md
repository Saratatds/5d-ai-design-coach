# Playbook 1: Set up this laptop and Google Cloud for the 5D AI Design Coach

You are the coding agent in Google Antigravity on a Windows 11 laptop. Your job is to install the tools and set up Google Cloud, so that Playbook 2 can build and deploy the 5D AI Design Coach. Read the whole playbook first, then work through the steps in order.

## Rules: follow these on every step

1. **Before each step, explain it in plain words**: what you're about to do, why the app needs it, the exact command, and roughly how long it takes. Then wait for my OK on anything that installs software, creates a cloud resource, or can cost money.
2. **When I have to do something myself, stop.** Write `USER ACTION:` followed by numbered instructions: the exact link to open, what to click, and what to tell you when done. Then wait. I do every sign-in, billing setup and API-key step myself.
3. **Never ask me for a password, and never print, log or save the Gemini API key.** The key goes only into Secret Manager, through a command I run myself in my own terminal (step 11).
4. **After each step, check that it worked**, e.g. with a version number or a `describe` command. Report `✅ Step N done` with the result, or `❌ Step N failed` with the error and your proposed fix.
5. If something is already installed or already exists, say so, show the version, and skip it. Don't reinstall.
6. Keep a log in `SETUP_REPORT.md` in this workspace. Add one line per step: status, version or resource name, and the time. Never write secrets into it.
7. Use PowerShell. Install software with `winget` where you can. After an install that changes PATH, tell me if I need to restart the Antigravity terminal.
8. Don't delete or change any Google Cloud project, billing account or resource you didn't create in this playbook.

## Fixed settings (use exactly these)

| Setting | Value |
|---|---|
| Region | `asia-south1` (Mumbai) |
| Project ID | `fived-coach-<4 random lowercase letters/digits>` (ask me first; I may already have one) |
| Firestore | Native mode, database `(default)`, location `asia-south1` |
| Secret name | `GEMINI_API_KEY` |
| Runtime service account | `coach-runner@<PROJECT_ID>.iam.gserviceaccount.com` |
| Python | 3.12 |

## Steps

### 1. Check the laptop
Show: Windows version, whether `winget` works, free disk space on C:, and which of these are already installed (with versions): git, python, node, gcloud.

### 2. Install Git
`winget install --id Git.Git -e`. Verify with `git --version`.

### 3. Install Python 3.12
`winget install --id Python.Python.3.12 -e`. Verify with `py -3.12 --version`.

### 4. Install Node.js LTS (optional; used only for frontend tooling)
Ask me first. `winget install --id OpenJS.NodeJS.LTS -e`. Verify with `node --version`.

### 5. Install the Google Cloud CLI
`winget install --id Google.CloudSDK -e`. Then restart the terminal and verify with `gcloud --version`.

### 6. Sign in to Google Cloud. USER ACTION
Run `gcloud auth login`, then `gcloud auth application-default login`. Each one opens a browser. Tell me to sign in there with my own Google account and allow access, then tell you when it's done. Verify with `gcloud auth list`.

### 7. Create or choose the project, and check billing. USER ACTION if billing is missing
- Ask whether I already have a project, e.g. one from the Gemini 4 Sprints credits. If not, create one: `gcloud projects create <PROJECT_ID> --name="5D AI Design Coach"`.
- Run `gcloud config set project <PROJECT_ID>`.
- Check billing with `gcloud billing projects describe <PROJECT_ID>`. If `billingEnabled` is not true, stop. Give me the link `https://console.cloud.google.com/billing/linkedaccount?project=<PROJECT_ID>` and tell me to link a billing account or the event credits myself.

### 8. Set the default region
Run `gcloud config set run/region asia-south1`. Verify with `gcloud config list`.

### 9. Enable the APIs (in one command)
```
gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com firestore.googleapis.com secretmanager.googleapis.com generativelanguage.googleapis.com logging.googleapis.com iam.googleapis.com
```
Explain in one line each what the app uses each API for. Verify with `gcloud services list --enabled`.

### 10. Create the Firestore database
`gcloud firestore databases create --location=asia-south1 --type=firestore-native`. If a database already exists, show its type and location and skip this step. Tell me that the app will store every run in the `runs` collection.

### 11. Create the Gemini API key and store it in Secret Manager. USER ACTION
Give me these instructions, and don't run the PowerShell part yourself:
1. Open https://aistudio.google.com/apikey and click **Create API key**. Choose project `<PROJECT_ID>`.
2. In **my own** PowerShell window (not the agent terminal), run this. It asks for the key without showing it:
```powershell
$s = Read-Host "Paste Gemini API key" -AsSecureString
$k = [Runtime.InteropServices.Marshal]::PtrToStringAuth([Runtime.InteropServices.Marshal]::SecureStringToBSTR($s))
$f = Join-Path $env:TEMP "gk.txt"; [IO.File]::WriteAllText($f, $k)
gcloud secrets create GEMINI_API_KEY --data-file=$f --replication-policy=automatic
Remove-Item $f; $k = $null
```
3. Tell you "key stored".

Then verify **without revealing the key**, using `gcloud secrets versions list GEMINI_API_KEY`. That shows only that a version exists.

### 12. Create the runtime service account and give it permissions
Create `coach-runner` and grant it these roles on the project:
- `roles/secretmanager.secretAccessor`: read the Gemini key
- `roles/datastore.user`: read and write runs in Firestore
- `roles/logging.logWriter`: write logs

Explain each role in one line. Also give my own account `roles/secretmanager.secretAccessor`, so the app can read the key locally through application-default credentials. Verify with `gcloud projects get-iam-policy`, filtered to these members.

### 13. Create the Python workspace
In this workspace, create the folder `app/`, a virtual environment `.venv` using Python 3.12, and `requirements.txt` with:
```
fastapi
uvicorn[standard]
google-genai
google-cloud-firestore
google-cloud-secret-manager
pydantic
pytest
httpx
```
Install them and show the installed versions. Create `.gitignore` with `.venv/`, `__pycache__/`, `.env`, `*.txt` logs, and `gk.txt`. Run `git init`.

### 14. Smoke tests (prove that everything is connected)
Write `app/smoke_test.py`, then run it. It must:
1. Read `GEMINI_API_KEY` from Secret Manager using application-default credentials, keeping it in memory only and never printing it.
2. Call `client.models.list()` with the `google-genai` SDK. Pick the **newest Gemini Flash** model and the **newest Gemini Pro** model that support `generateContent`. Print their names.
3. Ask the Flash model for JSON: `{"hello":"<one word>"}` with `response_mime_type="application/json"`, then parse it.
4. Write the document `runs/_smoke_test` to Firestore, read it back, then delete it.

Print one `PASS`/`FAIL` line per check. Save the two model names to `app/models.json`, e.g. `{"flash": "...", "pro": "..."}`, for Playbook 2.

### 15. Test deploy to Cloud Run
Make a tiny FastAPI app in `hello/` that returns `{"ok": true}` at `/`, then deploy it:
```
gcloud run deploy hello-check --source hello --region asia-south1 --service-account coach-runner@<PROJECT_ID>.iam.gserviceaccount.com --allow-unauthenticated
```
Explain that the first deploy asks to create an Artifact Registry repository, and that I should answer **Y**. Open the URL and confirm `{"ok": true}`. Then ask whether to delete `hello-check`. Recommend deleting it, since it was only a test.

## When all 15 steps are done

Finish `SETUP_REPORT.md` with:
- a table of all 15 steps and their status
- the project ID, region, the two Gemini model names, the service account, the Firestore location, and the secret name (without its value)
- anything that failed or that I still need to do
- one line: **"Ready for Playbook 2."**

Then show me the summary in chat.
