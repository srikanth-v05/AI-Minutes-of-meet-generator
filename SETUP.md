# 🛠️ MeetMind AI — Complete Setup Guide

> Step-by-step instructions to get the full system running locally.

---

## 📋 Prerequisites

Before you begin, make sure you have:

| Requirement | Version | Check Command |
|-------------|---------|---------------|
| **Python** | 3.10+ | `python --version` |
| **pip** | Latest | `pip --version` |
| **FFmpeg** | Latest | `ffmpeg -version` |
| **Google Chrome** | Latest | `chrome://version` |
| **Git** (optional) | Any | `git --version` |

---

## Step 1 — Install FFmpeg (Required for Audio Processing)

FFmpeg is needed by both Whisper and Pydub for audio format handling.

### Windows (choose one method):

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

## Step 2 — Set Up Python Backend

### 2.1 Create a Virtual Environment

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

### 2.2 Install Dependencies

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

### 2.3 Configure Environment Variables

```powershell
# Copy the example config
copy .env.example .env
```

Now open `.env` in your editor and fill in the required keys:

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

### 2.4 Get Your API Keys

#### Google Gemini (Recommended — Free tier available):
1. Go to [Google AI Studio](https://aistudio.google.com/apikey)
2. Click **"Create API Key"**
3. Copy the key → paste into `.env` as `GEMINI_API_KEY`

#### Hugging Face (Optional — Enables speaker identification):
1. Create account at [huggingface.co](https://huggingface.co/join)
2. Go to [Settings → Tokens](https://huggingface.co/settings/tokens)
3. Create a new token with **Read** access
4. **Important:** Accept the model license agreements:
   - Visit [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1) → Click **"Agree"**
   - Visit [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0) → Click **"Agree"**
5. Copy your token → paste into `.env` as `HF_AUTH_TOKEN`

> 💡 Without the HF token, the system still works — it just labels everything as `Speaker_1`.

### 2.5 Start the Backend Server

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
- Open http://localhost:8000/health in your browser
- You should see a JSON health response
- Open http://localhost:8000/docs for the interactive API docs

---

## Step 3 — Set Up Chrome Extension

### 3.1 Create Extension Icons

The extension needs PNG icon files. You can create simple ones with Python:

```powershell
# Make sure venv is activated
pip install Pillow

python -c "
from PIL import Image, ImageDraw, ImageFont
for size in [16, 32, 48, 128]:
    img = Image.new('RGBA', (size, size), (108, 92, 231, 255))
    draw = ImageDraw.Draw(img)
    # Draw a circle
    margin = size // 8
    draw.ellipse([margin, margin, size-margin, size-margin], fill=(162, 155, 254, 255))
    # Draw inner circle
    inner = size // 4
    draw.ellipse([inner, inner, size-inner, size-inner], fill=(108, 92, 231, 255))
    img.save(f'd:/gmeet/extension/icons/icon{size}.png')
    print(f'Created icon{size}.png')
print('All icons created!')
"
```

### 3.2 Load the Extension in Chrome

1. Open Chrome and navigate to: `chrome://extensions/`
2. Toggle **"Developer mode"** (top-right corner) → **ON**
3. Click **"Load unpacked"**
4. Browse to and select: `d:\gmeet\extension`
5. The extension should appear with the MeetMind AI icon

> ⚠️ If you see errors about missing icons, make sure Step 3.1 was completed.

### 3.3 Pin the Extension

1. Click the puzzle piece icon (🧩) in Chrome toolbar
2. Find **MeetMind AI**
3. Click the pin icon (📌) to keep it visible

---

## Step 4 — Test the Full System

### 4.1 Quick Backend Test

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

### 4.2 Full End-to-End Test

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

## 🔧 Troubleshooting

### Backend Issues

| Problem | Solution |
|---------|----------|
| `ModuleNotFoundError: No module named 'whisper'` | Run `pip install openai-whisper` (not just `whisper`) |
| `ffmpeg not found` | Install FFmpeg (Step 1) and restart terminal |
| `CUDA out of memory` | Switch to CPU: set `fp16=False` in transcription.py or use `WHISPER_MODEL=tiny` |
| `torch` install fails | Use the specific CPU URL: `pip install torch --index-url https://download.pytorch.org/whl/cpu` |
| Port 8000 in use | Use a different port: `uvicorn app.main:app --port 8001` |
| `GEMINI_API_KEY not configured` | Make sure `.env` file exists and has your key |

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

## 📁 File Reference

```
d:\gmeet\
├── SETUP.md                    ← You are here
├── README.md                   ← Project overview
├── .gitignore
│
├── backend/
│   ├── .env.example            ← Copy to .env and configure
│   ├── .env                    ← Your actual config (git-ignored)
│   ├── requirements.txt        ← Python dependencies
│   ├── venv/                   ← Virtual environment (created in Step 2.1)
│   └── app/
│       ├── main.py             ← FastAPI server + endpoints
│       ├── config.py           ← Settings loader
│       ├── pipeline.py         ← AI pipeline orchestrator
│       ├── database.py         ← SQLite storage
│       └── modules/
│           ├── transcription.py ← Whisper STT
│           ├── diarization.py   ← Pyannote speakers
│           ├── merger.py        ← Transcript + speaker merge
│           └── llm_engine.py    ← Gemini/OpenAI analysis
│
└── extension/
    ├── manifest.json            ← Chrome Extension config
    ├── popup/                   ← Extension UI
    ├── background/              ← Service worker (tab capture)
    ├── offscreen/               ← Audio recorder (MediaRecorder)
    ├── content/                 ← Google Meet page overlay
    └── icons/                   ← Extension icons (16/32/48/128.png)
```

---

## 🚀 Quick Start Summary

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

# 3. Load extension in Chrome
# chrome://extensions → Developer mode → Load unpacked → d:\gmeet\extension

# 4. Go to Google Meet → Click extension → Start Recording!
```
