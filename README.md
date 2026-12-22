# VoiceSales Logger

A voice-first field sales and support visit logger built with Streamlit and Groq.

## Problem statement

Field salespeople lose time taking handwritten notes and may miss requirements or follow-up dates. VoiceSales Logger converts a debrief into editable visit records, matches customers against the supplied master data, and stores the results in SQLite.

## Features

- Browser microphone recording and WAV/MP3/M4A upload
- Audio source tracking so a previous upload cannot replace a newer microphone recording
- Groq Whisper transcription directly from audio, followed by Groq multilingual structured extraction
- Spoken-language selection for English, Hindi, Telugu, Tamil, Kannada, Malayalam, Bengali, Marathi, Gujarati, and Urdu, with automatic detection available
- Multiple-customer extraction and correction-aware prompts
- RapidFuzz client matching
- Relative follow-up date resolution
- Editable WhatsApp/email-style follow-up drafts
- Persistent visit history and dashboard
- Separate SQLite audit history for voice-log and visit changes
- Customer directory
- API-free demo mode

The **Process Audio** button always processes the selected microphone recording or uploaded file. **Load demo example** is a separate action and displays sample visits without processing audio.

On **New Voice Log**, choose the recording's spoken language or leave it on
**Auto-detect**. Choose the preferred output language separately for extracted
visit notes and follow-up drafts.

## Architecture

```text
Streamlit UI -> Audio/Extraction services -> Groq API
                    |                         |
                    +-> Pydantic models       +-> JSON extraction
                    +-> RapidFuzz matching
                                        +-> Date/message services
                                        +-> SQLite visit and audit databases
```

## Project structure

```text
app.py
pages/
services/
models/
data/
assets/
tests/
.streamlit/
```

## Setup on Windows PowerShell

```powershell
cd "C:\Users\thota\OneDrive\Desktop\Voice ai"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

## Configure Groq

Add your Groq API key locally to `.streamlit/secrets.toml`:

```toml
GROQ_API_KEY = "your-key"
GROQ_TRANSCRIPTION_MODEL = "whisper-large-v3-turbo"
GROQ_EXTRACTION_MODEL = "openai/gpt-oss-20b"
```

Or set `GROQ_API_KEY` in the environment. The app reads the key from Streamlit
secrets or environment variables. Never commit real API keys;
`.streamlit/secrets.toml` is gitignored.

Groq 429 errors mean the account quota or rate limit was reached. The transcript
is retained so extraction can be retried after the limit resets or is increased
in the [Groq console](https://console.groq.com/settings/limits).

## Run

```powershell
streamlit run app.py
```

Use the sidebar to open Dashboard, New Voice Log, Visit History, or Customer Directory.

## Demo

Open **New Voice Log** and select **Load demo example**. Demo records are separate from microphone and uploaded audio processing.

## Tests

```powershell
pytest -q
```

The tests use temporary databases and mock the Groq client; no API key is required.

## Date interpretation

The workbook rule is used: `"Next <weekday>"` means the first such weekday after the reference date. If today is Tuesday, 22 December 2026, next Tuesday is 29 December 2026.

## Master data

`data/clients.csv` contains all 28 fictional customer records from the supplied workbook. The workbook's T2 product list is also included in `data/products.csv`.

## Deployment and storage

Streamlit Community Cloud can run the app, but SQLite storage is local to the container and may be lost or reset during app redeployment/restart. Use external persistent storage for production.

#DEPLOY WITH STREAMLIT LINK:https://voicefirst-field-sales-and-support-logger-nwfxaoepqd39o7kuth5j.streamlit.app/

- Transcription quality depends on the selected provider and audio clarity.
- M4A support depends on the API and browser.
- Demo mode is separate from real audio processing.
- No WhatsApp or email is sent automatically.
- No login or CRM integration.
- Original audio is processed in memory and is not saved; transcripts and visit fields are stored in SQLite.
