# Kaggle Writeup Draft — 5D AI Design Coach

> **Word count:** ~880 words (well under the strict **1,500-word maximum**)
> **Track to select:** `Gemini 4 Sprints` (Core themes: **Education** & **Hyper-localised / AI for India**)
> **Deadline:** **Tue Dec 29, 2026 — 23:59:59 IST**

---

## Form Fields to Fill on Kaggle

- **Title:** `5D AI Design Coach: Voice-First Multilingual AI Blueprint & Risk Mentor`
- **Subtitle:** `Guides students and first-time builders in India from a one-line spoken idea to a scored, production-ready AI architecture using Gemini 4 Helium & Cloud Run.`
- **Public Project Link:** `https://fived-coach-74910002564.asia-south1.run.app`
- **Public GitHub Repo:** `https://github.com/Saratatds/5d-ai-design-coach`
- **Public Demo Video Link:** https://youtu.be/eK3CtCI3mIE

---

## Detailed Analysis (Copy-Paste into Kaggle Writeup Editor)

### 1. Problem & Motivation (Education + AI for India)

Across colleges, hackathons, and developer sprints in India, thousands of students and first-time builders jump straight into writing prompt wrappers without defining measurable metrics, grounding data sources, or planning for real-world failure modes (such as rural 2G/3G latency, vernacular script mismatches, or hallucinated domain advice in agriculture and health). Language barriers compound this gap: many builders think clearest when speaking in **Telugu** or **Hindi**, yet almost all system-design tooling assumes fluent written English.

**5D AI Design Coach** solves this as an interactive, self-correcting AI design mentor. A learner types—or **speaks**—a single-line project idea in **English (`en-IN`)**, **Telugu (`te-IN`)**, or **Hindi (`hi-IN`)**, and receives a complete, rubric-verified engineering blueprint, architecture diagram, build checklist, and failure-risk audit—plus an iterative **post-build Re-check loop** that diagnoses real server error logs.

---

### 2. How the 5D Multi-Agent Pipeline Works

Rather than generating a single monolithic wall of text, our FastAPI orchestrator runs **five chained stage agents** sequentially, streaming live progress to the browser over **Server-Sent Events (SSE)** so the UI updates stage-by-stage in real time:

1. **Define:** Identifies target users, core problem, measurable success metrics, required datasets, constraints, and at most 3 high-impact open questions (flagging unknowns honestly instead of guessing).
2. **Design:** Selects concrete system components (5–7 modules), defines end-to-end data flow, justifies model selection, and outputs valid left-to-right **Mermaid (`flowchart LR`)** diagram code.
3. **Develop:** Produces a practical tech stack, a 1-week student MVP scope, and an ordered build checklist with explicit `done_when` verification criteria.
4. **Deploy:** Recommends serverless hosting (Google Cloud Run), deployment steps, observability, and cost guardrails.
5. **Debug:** Stress-tests the entire plan against **15 hardcoded real-world AI failure patterns (`F01–F15`)**—including *F04 No human fallback*, *F05 Hallucinated advice*, *F07 Too slow for context*, *F12 Wrong language or reading level*, *F13 Low-bandwidth constraints*, and *F14 Prompt injection*—ranking up to 7 concrete risks by severity (`high`, `medium`, `low`).

---

### 3. Strict Rubric Reviewer & Automatic Self-Correction

After **every single stage**, a separate **Reviewer call** grades that stage's JSON output from `1–5` across five engineering criteria (clamped strictly in code for a stage score out of `25` and an overall blueprint score out of `125`):

- **Specific:** Tailored to this exact idea, not generic boilerplate.
- **Consistent:** Aligned with all earlier stages' JSON outputs.
- **Buildable:** Realistic for a student to prototype in one week.
- **Honest:** Zero invented facts, datasets, citations, or false certainty.
- **Clear:** Concise and immediately actionable.

**Automatic Self-Correction (`< 18 / 25`):** If any stage scores below `18 / 25`, the orchestrator automatically **reruns that stage once** (`max 2 attempts`), injecting the reviewer's one-sentence `fix_hint` so weak or vague designs self-correct before downstream stages build on them.

---

### 4. Post-Build Re-Check, Error Log Diagnosis & Multilingual Access

Design coaching shouldn't end before writing code. After building a prototype, learners return to their saved run and use **Re-check everything**:

- **Error Log Upload & Diagnosis:** Learners can speak what broke (`🎤 Speak feedback`), paste observations, or **upload `.txt / .log / .json / .csv` server logs** (automatically extracting the last 80 lines / up to 6,000 characters). The backend loads the parent run from **Cloud Firestore**, re-evaluates all 5 stages, computes **per-stage score deltas (`↑ / ↓ / =`)**, and generates a **Diagnosed Issues table** linking each real crash or latency spike directly to `F01–F15`.
- **Plain Re-check:** Even without an error log, clicking Re-check re-audits the earlier plan using prior rubric feedback to tighten weak stages.
- **One-Click Gemini 4 Helium Translation (`POST /api/translate`):** Translates any saved blueprint across **English, Telugu, and Hindi** while preserving JSON keys, Mermaid diagram syntax, and severity tags.
- **Offline Export Anywhere:** Learners and mentors can click **`⬇ Download report`** (a standalone offline `.html` file with the **Mermaid architecture SVG embedded inline**), **`🖨 Save PDF`**, **`Download SVG`**, **`Download JSON`**, or **`Download error log`**.

---

### 5. Google Cloud & Gemini Architecture

- **Gemini Models (`google-genai` SDK):** Powered by **`gemini-4-helium`** in structured JSON mode (`response_mime_type="application/json"`), backed by a resilient multi-model fallback chain (`gemini-3.5-flash` → `gemini-3.5-flash-lite` → `gemini-3.1-flash-lite`) with 60-second non-blocking timeouts and exponential backoff retries on `429`/`5xx`.
- **Compute & Streaming:** Containerized **Python 3.12 + FastAPI + Uvicorn** service deployed on **Google Cloud Run (`asia-south1`, Mumbai)**, built via **Cloud Build** and stored in **Artifact Registry**.
- **Persistence & Security:** Every run and parent-linked re-check is stored in **Cloud Firestore (Native mode, `runs` collection)**. API credentials live exclusively in **Google Cloud Secret Manager (`GEMINI_API_KEY`)** under least-privilege **IAM** (`coach-runner`), paired with prompt-delimiter isolation (`<<<IDEA ... IDEA>>>`, `<<<REPORT ... REPORT>>>`), strict `textContent` DOM rendering (`securityLevel: "strict"` for Mermaid), input caps, and per-IP rate limiting.
- **Agentic Engineering:** Designed, tested (`pytest` + live multilingual E2E), and deployed in **Google Antigravity**.

---

### 6. Live Verification Results

On our live Cloud Run deployment (`https://fived-coach-74910002564.asia-south1.run.app`), testing *"A crop-advice app for farmers in Telangana"* scored **`115 / 125`** on the initial run (`runs/my8b8gup8461`), and after submitting field error logs (`audio/ogg` HTTP 400 failure, low-similarity price guesses, 8s cold start) in **Re-check**, improved to **`125 / 125` (`↑10`, `runs/my8bbrfasqds`)** while automatically mapping all three production issues to **`F13`**, **`F05`**, and **`F07`**.
