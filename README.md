# 🧠 MeetMind AI — Google Meet Intelligence System

> AI-powered meeting transcription, speaker identification, and intelligent analysis for Google Meet.

---

## 📖 Overview

**MeetMind AI** is a full-stack application that records audio from Google Meet calls, transcribes it using OpenAI Whisper, identifies individual speakers with Pyannote, and uses an LLM (Gemini or OpenAI) to generate structured meeting minutes — all accessible from a Chrome Extension.

---

## 🏗️ Architecture

```
Chrome Extension (Manifest V3)
    ├── Popup (UI) ──→ Start/Stop Recording
    ├── Service Worker ──→ tabCapture API ──→ Offscreen Document
    │                                         └── MediaRecorder (audio/webm)
    └── Content Script ──→ Recording indicator on Google Meet page

         ↓ (audio/webm via HTTP POST)

FastAPI Backend (Python)
    ├── Audio Upload & Validation
    └── AI Pipeline (parallel):
        ├── Step 1: Whisper (Speech-to-Text) ──→ Timestamped segments
        ├── Step 2: Pyannote (Speaker Diarization) ──→ Speaker segments
        ├── Step 3: Merger ──→ Speaker-labeled transcript
        └── Step 4: LLM (Gemini/OpenAI) ──→ Structured JSON
             ↓
        SQLite Database (persistence)
```

---

## 🧩 Components

### 1. Chrome Extension (`/extension`)

| File | Purpose |
|------|---------|
| `manifest.json` | Manifest V3 config — permissions for `tabCapture`, `activeTab`, `storage`, `offscreen`; scoped to `meet.google.com` |
| `popup/popup.html` | Rich UI with recording controls, processing steps, and tabbed results (Summary, Transcript, Actions, Details) |
| `popup/popup.js` | `MeetMindPopup` class — manages recording lifecycle, backend communication, result display, waveform animation, JSON export |
| `popup/popup.css` | Styling (Inter font, Material Icons, animations) |
| `background/service-worker.js` | Orchestrates tab audio capture via `chrome.tabCapture.getMediaStreamId()`, delegates recording to offscreen document |
| `offscreen/offscreen.js` | `MediaRecorder` in an offscreen document (required since service workers can't use MediaRecorder); records as `audio/webm;codecs=opus`, returns base64 data URL |
| `content/content.js` | Injects a floating "MeetMind Recording" indicator pill on the Google Meet page |
| `content/content.css` | Styles for the recording indicator |

**Recording Flow:**
1. User clicks **Start Recording** in popup
2. Popup → Service Worker: `startRecording`
3. Service Worker captures tab audio stream ID via `tabCapture`
4. Offscreen document uses `MediaRecorder` to record audio chunks
5. User clicks **Stop Recording**
6. Offscreen encodes audio blob as **base64 data URL** → sends back to service worker → popup
7. Popup converts base64 to Blob and POSTs to backend `/process-meeting`

### 2. FastAPI Backend (`/backend`)

| File | Purpose |
|------|---------|
| `app/config.py` | `Settings` class loading from `.env` — LLM provider, API keys, Whisper model, server config, paths |
| `app/main.py` | FastAPI app with endpoints: `GET /health`, `POST /process-meeting`, `GET /meetings`, `GET /meetings/{id}` |
| `app/pipeline.py` | `MeetingPipeline` — orchestrates the 4-step AI processing pipeline |
| `app/database.py` | `Database` class — SQLite persistence for processed meetings |
| `app/modules/transcription.py` | `TranscriptionEngine` — Whisper STT with lazy model loading |
| `app/modules/diarization.py` | `DiarizationEngine` — Pyannote speaker diarization with graceful fallback |
| `app/modules/merger.py` | `TranscriptMerger` — merges Whisper segments with speaker labels via maximum-overlap algorithm |
| `app/modules/llm_engine.py` | `LLMEngine` — Gemini/OpenAI powered meeting analysis with single-prompt and multi-prompt strategies |

### 3. AI Pipeline Details

| Step | Module | Model | Input | Output |
|------|--------|-------|-------|--------|
| 1 | `TranscriptionEngine` | OpenAI Whisper (`base` default) | WAV audio | `[{start, end, text}, ...]` |
| 2 | `DiarizationEngine` | `pyannote/speaker-diarization-3.1` | WAV audio | `[{start, end, speaker}, ...]` |
| 3 | `TranscriptMerger` | — (algorithmic) | Steps 1+2 | `"[00:00] Speaker_1: text\n..."` |
| 4 | `LLMEngine` | Gemini 2.0 Flash / GPT-4o-mini | Step 3 text | Structured JSON |

**Key design choices:**
- Steps 1 & 2 run **in parallel** (`asyncio.gather`) for performance
- Diarization is **non-fatal** — if it fails or HF token is missing, all speech is attributed to `Speaker_1`
- LLM engine supports a **multi-prompt mode** (clean → summarize → extract actions) for higher accuracy, toggled by `self.multi_prompt`
- Audio is converted to WAV via `pydub` if uploaded in other formats

### 4. LLM Output Schema

The LLM extracts the following structured JSON:

```json
{
  "meeting_title": "",
  "participants": [],
  "executive_summary": "",
  "discussion_points": [],
  "decisions": [],
  "action_items": [
    {
      "person": "",
      "task": "",
      "deadline": ""
    }
  ],
  "deadlines": [],
  "sentiment": "Positive | Neutral | Tense | Mixed"
}
```

---

## 📋 Prerequisites

| Requirement | Version | Check Command |
|-------------|---------|---------------|
| **Python** | 3.10+ | `python --version` |
| **pip** | Latest | `pip --version` |
| **FFmpeg** | Latest | `ffmpeg -version` |
| **Google Chrome** | Latest | `chrome://version` |
| **Git** (optional) | Any | `git --version` |

---

## 🛠️ Setup Guide

### Step 1 — Install FFmpeg (Required for Audio Processing)

FFmpeg is needed by both Whisper and Pydub for audio format handling.

#### Windows (choose one method):

**Option A — winget (recommended):**
```powershell
winget install Gyan.FFmpeg
```

**Option B — Chocolatey:**
```powershell
choco install ffmpeg
```

**Option C — Manual:**
1. Download from https://www.gyan.dev/ffmpeg/builds/
2. Download the `ffmpeg-release-essentials.zip`
3. Extract to `C:\ffmpeg`
4. Add `C:\ffmpeg\bin` to your System PATH:
   - Search "Environment Variables" in Windows
   - Edit `Path` → Add `C:\ffmpeg\bin`
5. Restart your terminal

**Verify:**
```powershell
ffmpeg -version
```

---

### Step 2 — Set Up the Python Backend

#### 2.1 Create a Virtual Environment

```powershell
cd d:\gmeet\backend

# Create virtual environment
python -m venv venv

# Activate it
.\venv\Scripts\Activate.ps1
```

> ⚠️ If you get a PowerShell execution policy error, run:
> ```powershell
> Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
> ```

#### 2.2 Install Dependencies

```powershell
# Upgrade pip first
pip install --upgrade pip

# Install PyTorch (CPU version — smaller download)
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu

# OR for NVIDIA GPU (much faster Whisper processing):
# pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121

# Install all other dependencies
pip install -r requirements.txt
```

> 💡 **Note:** The full install (especially PyTorch + Whisper) is ~2-3 GB.
> GPU version of PyTorch is larger but will make transcription significantly faster.

#### 2.3 Configure Environment Variables

```powershell
# Copy the example config
copy .env.example .env
```

Open `.env` in your editor and fill in the required keys:

```env
# ── REQUIRED ──────────────────────────────────────────────

# Choose your LLM provider (gemini or openai)
LLM_PROVIDER=gemini

# Google Gemini API Key (if using Gemini)
# Get yours at: https://aistudio.google.com/apikey
GEMINI_API_KEY=your_key_here

# ── OPTIONAL ──────────────────────────────────────────────

# OpenAI API Key (only if LLM_PROVIDER=openai)
# Get yours at: https://platform.openai.com/api-keys
OPENAI_API_KEY=your_key_here

# Hugging Face Token (enables speaker diarization)
# Get yours at: https://huggingface.co/settings/tokens
# Then accept the model terms at:
#   https://huggingface.co/pyannote/speaker-diarization-3.1
#   https://huggingface.co/pyannote/segmentation-3.0
HF_AUTH_TOKEN=your_token_here

# Whisper model size: tiny | base | small | medium | large
# tiny  = fastest, least accurate (~75 MB)
# base  = good balance (~140 MB)  ← default
# small = better accuracy (~460 MB)
# medium = high accuracy (~1.5 GB)
# large = best accuracy (~3 GB)
WHISPER_MODEL=base
```

#### 2.4 Get Your API Keys

**Google Gemini (Recommended — Free tier available):**
1. Go to [Google AI Studio](https://aistudio.google.com/apikey)
2. Click **"Create API Key"**
3. Copy the key → paste into `.env` as `GEMINI_API_KEY`

**Hugging Face (Optional — Enables speaker identification):**
1. Create account at [huggingface.co](https://huggingface.co/join)
2. Go to [Settings → Tokens](https://huggingface.co/settings/tokens)
3. Create a new token with **Read** access
4. **Important:** Accept the model license agreements:
   - Visit [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1) → Click **"Agree"**
   - Visit [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0) → Click **"Agree"**
5. Copy your token → paste into `.env` as `HF_AUTH_TOKEN`

> 💡 Without the HF token, the system still works — it just labels everything as `Speaker_1`.

#### 2.5 Start the Backend Server

```powershell
# Make sure venv is activated
cd d:\gmeet\backend
.\venv\Scripts\Activate.ps1

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
INFO:     🧠 MeetMind AI Backend Starting...
INFO:     ✅ Database initialized
INFO:     🚀 Server ready at http://0.0.0.0:8000
```

**Verify it works:**
- Open http://localhost:8000/health in your browser → JSON health response
- Open http://localhost:8000/docs → interactive Swagger API docs

---

### Step 3 — Set Up Chrome Extension

#### 3.1 Generate Extension Icons (if missing)

The extension needs PNG icon files. Generate them with:

```powershell
cd d:\gmeet\extension\icons
python generate_icons.py
```

This creates `icon16.png`, `icon32.png`, `icon48.png`, and `icon128.png`.

#### 3.2 Load the Extension in Chrome

1. Open Chrome and navigate to: `chrome://extensions/`
2. Toggle **"Developer mode"** (top-right corner) → **ON**
3. Click **"Load unpacked"**
4. Browse to and select: `d:\gmeet\extension`
5. The extension should appear with the MeetMind AI icon

> ⚠️ If you see errors about missing icons, make sure Step 3.1 was completed.

#### 3.3 Pin the Extension

1. Click the puzzle piece icon (🧩) in Chrome toolbar
2. Find **MeetMind AI**
3. Click the pin icon (📌) to keep it visible

---

### Step 4 — Test the Full System

#### 4.1 Quick Backend Test

With the backend running, you can test with a sample audio file:

```powershell
# Test with any .wav file you have
curl -X POST http://localhost:8000/process-meeting -F "audio=@your_audio_file.wav"
```

Or use the interactive docs at http://localhost:8000/docs:
1. Expand `POST /process-meeting`
2. Click **"Try it out"**
3. Upload an audio file
4. Click **"Execute"**

#### 4.2 Full End-to-End Test

1. Make sure the backend is running (`uvicorn app.main:app --reload --port 8000`)
2. Open Chrome and go to [Google Meet](https://meet.google.com)
3. Join or start a meeting
4. Click the **MeetMind AI** extension icon
5. Check the connection status shows **"Backend Connected"**
6. Click **"Start Recording"** → you should see the timer and waveform
7. Have a conversation (or let the meeting run)
8. Click **"Stop Recording"**
9. Watch the processing steps: Transcribing → Identifying Speakers → AI Analysis
10. View your results in the tabbed interface!

---

## 🔌 API Reference

### `GET /health`
Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "service": "MeetMind AI",
  "version": "1.0.0",
  "timestamp": "2026-02-20T01:00:00+00:00",
  "models": {
    "whisper": "base",
    "llm_provider": "gemini",
    "diarization": "pyannote"
  }
}
```

### `POST /process-meeting`
Process a meeting audio file through the complete AI pipeline.

**Input:** `multipart/form-data` with field `audio` (`.wav`, `.webm`, `.mp3`, `.ogg`)

**Response:**
```json
{
  "meeting_id": "uuid",
  "transcript": "[00:00] Speaker_1: ...",
  "minutes": { "meeting_title": "", "participants": [], "..." : "..." },
  "summary": "Executive summary text...",
  "sentiment": "Positive"
}
```

### `GET /meetings`
List all processed meetings.

### `GET /meetings/{meeting_id}`
Get a specific meeting by ID.

---

## 🔧 Troubleshooting

### Backend Issues

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: No module named 'whisper'` | Run `pip install openai-whisper` (not just `whisper`) |
| `ffmpeg not found` | Install FFmpeg (Step 1) and restart terminal |
| `CUDA out of memory` | Switch to CPU: use `WHISPER_MODEL=tiny` in `.env` |
| `torch` install fails | Use the specific CPU URL: `pip install torch --index-url https://download.pytorch.org/whl/cpu` |
| Port 8000 in use | Use a different port: `uvicorn app.main:app --port 8001` |
| `GEMINI_API_KEY not configured` | Make sure `.env` file exists with your key |

### Extension Issues

| Problem | Solution |
|---------|----------|
| Extension won't load | Check `manifest.json` has no syntax errors |
| "Backend Disconnected" | Make sure backend is running at `http://localhost:8000` |
| No audio captured | Make sure you're on a Google Meet tab and allowed tab capture |
| `tabCapture` permission error | Chrome MV3 requires user gesture — click the extension first |
| Icons not showing | Generate icons per Step 3.1 |

### Speaker Diarization Issues

| Problem | Solution |
|---------|----------|
| All speech is `Speaker_1` | Set `HF_AUTH_TOKEN` in `.env` |
| Pyannote download fails | Accept model licenses on HuggingFace (see Step 2.4) |
| Diarization too slow | This is normal on CPU (~1-3 min for 10 min audio) |
| `pyannote` import error | Run `pip install pyannote.audio` separately |

---

## 📁 Project Structure

```
gmeet/
├── README.md                    ← You are here
├── SETUP.md                     ← Extended setup reference
├── .gitignore
│
├── backend/
│   ├── .env.example             ← Copy to .env and configure
│   ├── .env                     ← Your actual config (git-ignored)
│   ├── requirements.txt         ← Python dependencies
│   ├── venv/                    ← Virtual environment (created in setup)
│   └── app/
│       ├── __init__.py          ← App package marker
│       ├── main.py              ← FastAPI server + endpoints
│       ├── config.py            ← Settings loader
│       ├── pipeline.py          ← AI pipeline orchestrator
│       ├── database.py          ← SQLite storage
│       └── modules/
│           ├── __init__.py      ← Modules package marker
│           ├── transcription.py ← Whisper STT engine
│           ├── diarization.py   ← Pyannote speaker engine
│           ├── merger.py        ← Transcript + speaker merge
│           └── llm_engine.py    ← Gemini/OpenAI analysis
│
└── extension/
    ├── manifest.json            ← Chrome Extension config (MV3)
    ├── popup/                   ← Extension popup UI
    │   ├── popup.html
    │   ├── popup.css
    │   └── popup.js
    ├── background/              ← Service worker (tab capture)
    │   └── service-worker.js
    ├── offscreen/               ← Audio recorder (MediaRecorder)
    │   ├── offscreen.html
    │   └── offscreen.js
    ├── content/                 ← Google Meet page overlay
    │   ├── content.js
    │   └── content.css
    └── icons/                   ← Extension icons (16/32/48/128.png)
        └── generate_icons.py
```

---

## 🚀 Quick Start

```powershell
# 1. Backend setup
cd d:\gmeet\backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
copy .env.example .env
# Edit .env with your API keys

# 2. Start backend
uvicorn app.main:app --reload --port 8000

# 3. Generate extension icons (if missing)
cd d:\gmeet\extension\icons
python generate_icons.py

# 4. Load extension in Chrome
# chrome://extensions → Developer mode → Load unpacked → d:\gmeet\extension

# 5. Go to Google Meet → Click extension → Start Recording!
```

---

## ⚙️ Tech Stack

| Layer | Technology |
|-------|-----------|
| **Frontend** | Chrome Extension (Manifest V3), Vanilla JS, Inter font, Material Icons |
| **Backend** | FastAPI, Python 3.10+ |
| **STT** | OpenAI Whisper (local) |
| **Diarization** | Pyannote Audio 3.1 (HuggingFace) |
| **LLM** | Google Gemini 2.0 Flash (default) / OpenAI GPT-4o-mini |
| **Database** | SQLite |
| **Audio** | pydub, MediaRecorder (webm/opus) |
