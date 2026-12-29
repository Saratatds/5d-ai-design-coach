# Demo video: hand-off for Antigravity

Files in this folder:

| File | What it is |
|---|---|
| `5D_AI_Design_Coach_demo_video.mp4` | Final demo video, 2:51, 1920x1080, narrated by Sarat |
| `5D_AI_Design_Coach_narration.mp3` | The narration audio on its own |
| `KAGGLE_WRITEUP.md` | Kaggle write-up; line 15 needs the public video link |

## YouTube (done)

Published as **Public** on YouTube: https://youtu.be/eK3CtCI3mIE
Kaggle's Media Gallery takes YouTube links only, so use this link there.
`5D_AI_Design_Coach_demo_video_youtube.mp4` is the 9 MB copy that was uploaded (same video, smaller file).
`KAGGLE_WRITEUP.md` line 15 already has the link.

## What to do (before the YouTube upload, kept for reference)

1. Upload `5D_AI_Design_Coach_demo_video.mp4` where the Kaggle submission needs it (Sarat chooses the destination and visibility).
2. Paste the public link into `KAGGLE_WRITEUP.md`, line 15: `**Public Demo Video Link:**`.
3. Do not commit the .mp4 or .mp3 to git (about 30 MB). `submission/` is already in `.gcloudignore`, so it never goes into the Cloud Run image.

## Video contents (for the write-up)

- 0:00 Intro: Sarat, AI Architect and Lead Consultant
- 0:09 Business use case: AI demos break in front of customers
- 0:25 The coach checks 15 failure patterns; three broad examples (state, hallucination, timeouts)
- 0:54 The 5D AI Design Coach and its 25-point rubric per stage
- 1:09 Architecture on Google Cloud (Cloud Run, Gemini, Firestore, Secret Manager, Cloud Logging)
- 1:24 Live demo: one idea, five stages, 114/125, risks ranked with fixes
- 2:15 Re-check after feedback: 114 to 122, each problem diagnosed
- 2:37 Who it helps, roadmap, thank you
- Live app: https://fived-coach-74910002564.asia-south1.run.app
