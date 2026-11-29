# NepCap
 
Automatic **Nepali captions** for short podcast-style videos. Upload a clip, and NepCap finds the speech, writes and corrects the text, splits it into short **colour-coded captions** (one colour per speaker), lets you fix mistakes in a web editor, and burns the result into the video, ready for YouTube Shorts.
 
Built for a friend's podcast, and as a portfolio project.
 
---
 
## What it does
 
- **Input:** a short video (about 1-2 minutes) with one or two speakers.
- **Output:** the same video with burned-in captions, plus `captions.srt` and `captions.ass`.
- **Captions:** at most ~5 words at a time, a different colour for host, guest and voice-over, placed above the YouTube bottom UI.
- **Editor:** edit text, timing and speaker, split or delete captions, pick a caption style, preview an exact frame, then render.
## Why a pipeline?
 
A single Whisper pass is poor for Nepali: it drifts into Hindi, mishears words, and gives no useful timestamps. So each stage does one job:
 
```
video.mp4
  1. audio     decode the audio
  2. vad       find where speech happens           -> pieces.json
  3. draft     Whisper writes rough text per piece -> draft.json
  4. correct   Gemini listens, fixes text, tags speakers -> corrected.json
  5. captions  split into short timed captions     -> captions.json
  6. render    write .ass / .srt, burn in with FFmpeg -> output.mp4
```
 
Every stage saves its result and is skipped next time if the file already exists. If Gemini fails, the draft text is used instead.
 
## Tech stack
 
| Part | Tools |
|---|---|
| Speech detection and draft | `faster-whisper` (CTranslate2), a Nepali Whisper fine-tune, built-in VAD |
| Correction and speaker tags | Google Gemini (via `google-genai`, or pasted manually from AI Studio) |
| Video and subtitles | FFmpeg with libass, ASS/SRT files |
| Backend | Python 3.12, FastAPI, background jobs, one folder per job |
| Frontend | Vite, React, React Router, Radix UI, Lucide icons, plain CSS |
 
## Project layout
 
```
NepCap/
├── backend/
│   ├── cli.py              run the pipeline from the command line
│   ├── app/
│   │   ├── main.py         FastAPI server (also serves frontend/dist)
│   │   ├── api/            endpoints: jobs, project (editor data), settings
│   │   └── core/           pipeline, models, styles, languages, jobs
│   │       └── stages/     audio, vad, draft, correct, captions, render
│   ├── prompts/            the text sent to Gemini
│   ├── fonts/  models/  data/   (not in git)
│   └── scripts/convert_model.py
└── frontend/
    └── src/                pages, components, hooks, api.js, styles.css
```
 
`app/core/` contains no web code, so the command line and the web app run exactly the same pipeline.
 
## Quick start
 
**Backend** (from `backend/`, Python 3.12 virtual environment active):
 
```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --reload-dir app --port 8000
```
 
**Frontend** (from `frontend/`, Node 20+):
 
```bash
npm install
npm run dev        # open http://localhost:5173
```
 
For production, run `npm run build` and start only the backend; it serves `frontend/dist` at `http://localhost:8000`.
 
**Command line:**
 
```bash
python cli.py video.mp4 --tags tagged.txt            # manual Gemini text
GEMINI_API_KEY=... python cli.py video.mp4 --device cuda
python cli.py video.mp4 --style bold-pop --position top
python cli.py --list-styles
```
 
## What you need to provide
 
| Item | Notes |
|---|---|
| Whisper model | converted `large_nepali_ct2` folder in `backend/models/` (about 3 GB) |
| Font | Noto Sans Devanagari static `.ttf` files in `backend/fonts/` |
| FFmpeg | a build **with libass**, otherwise render and exact preview are unavailable (`.srt` and `.ass` still work) |
| GPU (recommended) | NVIDIA with CUDA 12 for a usable draft speed; CPU works but is very slow |
| Gemini key | entered on the Settings page, stored in `backend/data/keys.json` (never committed) |
 
## Caption styles
 
Six templates: `classic`, `bold-pop`, `boxed`, `minimal`, `center-big`, `top-news`. Each controls font, size, per-speaker colours, outline or box, position, margin and animation (`none`, `fade`, `pop`), and can be customised in the editor.
 
## Status
 
| Area | State |
|---|---|
| Pipeline stages 1-6, styles, CLI | done; first real run worked end to end |
| FastAPI backend | done and running |
| React frontend and editor | done; first real upload through the UI still to be confirmed |
| Tests | none yet (an earlier suite was lost); to be rewritten |
| Real Whisper load in a web job, real Gemini call, Devanagari shaping in the burned-in video | not yet verified |
 
## Roadmap
 
1. First real upload through the web UI.
2. Set up on the friend's GPU computer (model, fonts, FFmpeg with libass).
3. Write the test suite.
4. English karaoke-style word highlighting.
5. Clipping tool (cut clips from a long video, vertical reframe, export presets, title and hashtags).
6. Upload to YouTube Shorts and Instagram Reels.
## Privacy and security
 
- The Gemini key stays on the server; the browser only sees a masked copy.
- With Gemini on, the video's **audio is uploaded to Google**, and free-tier data may be used by Google to improve its products.
- Never commit `keys.json`, `.env`, videos, models, or pasted Gemini text (`tagged*.txt`).
## Credits
 
Nepali Whisper fine-tune by Dragneel (`whisper-large-v3-nepali-openslr`), converted to CTranslate2. Built on faster-whisper, FFmpeg, FastAPI, React, Radix UI and Lucide.