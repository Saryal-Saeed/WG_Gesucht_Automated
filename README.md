# 🏠 WG-Gesucht Auto-Apply

AI-powered personal tool for automating flat applications on [WG-Gesucht.de](https://www.wg-gesucht.de).  
Discovers new listings, scores them against your preferences, generates personalised messages, and sends them automatically.

---

## ✨ Features

- **Automated Crawling** — Polls WG-Gesucht every N minutes for new listings
- **AI Scoring** — Rates each listing 0–100 against your preferences
- **Smart Analysis** — Detects listing tone, language, values, and unique hooks
- **Personalised Messages** — Generates warm, human-sounding applications (not templates)
- **Auto-Send** — Automatically sends messages for high-scoring listings
- **Dashboard UI** — Clean dark-mode interface to manage everything
- **Switchable LLMs** — Supports Google Gemini, Anthropic Claude, and OpenAI GPT models
- **Anti-Detection** — Random delays, realistic user-agent, persistent browser profile
- **CAPTCHA Handling** — Manual or automated via 2captcha API
- **Dry Run Mode** — Test the full pipeline without sending messages

---

## 📋 Prerequisites

- **Python 3.11+** — [Download](https://www.python.org/downloads/)
- **API Key** — Google Gemini, Anthropic Claude, or OpenAI
- **WG-Gesucht Account** — Active account with login credentials

---

## 🚀 Installation

### 1. Clone the repository

```bash
git clone <your-repo-url>
cd WG
```

### 2. Create a virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Playwright browsers

```bash
playwright install chromium
```

### 5. Configure environment

```bash
# Copy the example env file
copy .env.example .env     # Windows
cp .env.example .env       # Linux/Mac
```

Edit `.env` with your credentials:

```env
# Required
WG_EMAIL=your_email@example.com
WG_PASSWORD=your_password
ANTHROPIC_API_KEY=sk-ant-xxxxx

# Optional
LLM_PROVIDER=gemini
GEMINI_MODEL=gemini-3.0-flash
SCORING_MODEL=gemini-2.0-flash
DRY_RUN=true              # Set to false when ready to send for real
```

---

## ▶️ Running

```bash
uvicorn main:app --reload
```

Or directly:

```bash
python main.py
```

Open your browser to **http://127.0.0.1:8000**

---

## 🎯 First-Run Flow

1. **Fill Profile** → Go to the Profile tab and enter your details (name, occupation, hobbies, lifestyle, etc.)
2. **Set Filters** → Go to Settings and configure your search cities, price range, and district preferences
3. **Enable Dry Run** → Keep `DRY_RUN=true` in Settings to test without sending
4. **Start Crawler** → Click "Start Crawler" in the header
5. **Review Listings** → Check the Dashboard for scored listings, edit AI drafts, approve or skip
6. **Go Live** → Once satisfied, disable Dry Run and let it auto-send

---

## 🏗️ Project Structure

```
WG/
├── main.py                  # FastAPI entry point
├── config.py                # All settings from .env
├── .env.example             # Environment template
├── requirements.txt         
├── database/
│   ├── models.py            # SQLAlchemy models
│   └── db.py                # DB init + sessions
├── crawler/
│   ├── browser.py           # Playwright browser management
│   ├── scraper.py           # Listing discovery + extraction
│   └── sender.py            # Message sending
├── ai/
│   ├── llm_client.py        # Provider abstraction
│   ├── scorer.py             # Listing scoring (Step 1)
│   ├── analyser.py           # Listing analysis (Step 2)
│   └── generator.py          # Message generation (Step 3)
├── scheduler/
│   └── jobs.py              # APScheduler polling loop
├── api/
│   └── routes.py            # FastAPI REST routes
└── frontend/
    ├── index.html           # Dashboard SPA
    ├── style.css            # Dark-mode styles
    └── app.js               # Dashboard JavaScript
```

---

## 🤖 AI Pipeline

The tool uses a **3-step AI chain** for each listing:

| Step | Purpose | Model | Cost |
|------|---------|-------|------|
| 1. **Scorer** | Rate listing match 0–100 | Gemini Flash / Haiku / GPT-4o Mini | Low |
| 2. **Analyser** | Extract tone, hooks, values | Gemini Flash / Sonnet / GPT-4o | Medium |
| 3. **Generator** | Write personalised message | Gemini Flash / Sonnet / GPT-4o | Medium |

---

## ⚙️ Configuration

All settings can be changed via the Dashboard UI (Settings tab) or `.env` file:

| Setting | Default | Description |
|---------|---------|-------------|
| `LLM_PROVIDER` | `anthropic` | `gemini`, `anthropic`, or `openai` |
| `GEMINI_MODEL` | `gemini-3.0-flash` | Main model for analysis + generation (if using Gemini) |
| `ANTHROPIC_MODEL` | `claude-sonnet-4-5` | Main model for analysis + generation (if using Anthropic) |
| `SCORING_MODEL` | `claude-haiku-4-5` | Fast model for scoring |
| `DRY_RUN` | `true` | Print messages instead of sending |
| `auto_send_above` | `85` | Auto-send threshold score |
| `skip_below` | `65` | Auto-skip threshold score |
| `poll_interval_minutes` | `5` | How often to check for new listings |

---

## 🔒 Security Notes

- Credentials are **never** hard-coded — always read from `.env`
- Browser profile is persisted locally in `./browser_profile/`
- All data stored in local SQLite DB at `./data/wg_apply.db`
- This is a **personal tool** — no auth, no multi-user support, no external access

---

## ⚠️ Disclaimer

This tool is for **personal, non-commercial use only**. Use responsibly and be aware of WG-Gesucht's terms of service. The housing market is challenging — this tool helps you respond faster, but please be respectful of other applicants and landlords.
