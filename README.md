# 🏠 WG-Gesucht Auto-Apply

> AI-powered apartment application automation platform that discovers, scores, 
> and auto-applies to housing listings on WG-Gesucht.de

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)]()
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)]()
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)]()
[![CI Status](https://github.com/Saryal-Saeed/WG_Gesucht_Automated/actions/workflows/ci.yml/badge.svg)]()

## 🎯 Problem Statement
Finding housing in German cities is extremely competitive, often requiring users to refresh pages constantly and apply within minutes of a new listing. This project solves that problem by automating the entire pipeline: from discovering new listings to analyzing them against personal preferences, generating tailored application messages using LLMs, and automatically sending them.

## 🏗️ Architecture
```mermaid
graph TD
    A[Frontend React/TS] -->|API Calls| B(FastAPI Backend)
    B --> C[(SQLite Database)]
    D[Playwright Crawler] -->|Found Listings| B
    B -->|Score & Generate| E[AI Engine Gemini/Claude/OpenAI]
    E -->|Personalized Message| B
    B -->|Send Message| D
```

## ✨ Features

- **Automated Crawling** — Polls WG-Gesucht every N minutes for new listings
- **AI Scoring** — Rates each listing 0–100 against your preferences
- **Smart Analysis** — Detects listing tone, language, values, and unique hooks
- **Personalised Messages** — Generates warm, human-sounding applications (not templates)
- **Auto-Send** — Automatically sends messages for high-scoring listings
- **Dashboard UI** — Clean dark-mode interface to manage everything
- **Switchable LLMs** — Supports Google Gemini, Anthropic Claude, and OpenAI GPT models
- **Anti-Detection** — Random delays, realistic user-agent, persistent browser profile
- **Dry Run Mode** — Test the full pipeline without sending messages

## 🚀 Quick Start (Docker)

The easiest way to run the application is using Docker.

```bash
git clone https://github.com/Saryal-Saeed/WG_Gesucht_Automated.git
cd WG_Gesucht_Automated

# Configure your environment variables
cp .env.example .env
# Edit .env with your credentials and API keys

# Start the application
docker-compose up -d
```

Open your browser to **http://localhost:8000**

## 💻 Manual Installation

### 1. Prerequisites
- **Python 3.11+**
- **API Key** — Google Gemini, Anthropic Claude, or OpenAI
- **WG-Gesucht Account**

### 2. Setup
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
```

### 3. Configure
```bash
cp .env.example .env
# Edit .env with your credentials
```

### 4. Run
```bash
uvicorn main:app --reload
```

## 🧪 Testing

```bash
# Run unit and integration tests
pytest tests/ -v
```

## 🤝 Contributing

Contributions are welcome! Please read our [Contributing Guidelines](CONTRIBUTING.md) for details on our code of conduct and the process for submitting pull requests.

## 🛡️ Security

If you discover a security vulnerability, please see our [Security Policy](SECURITY.md).

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
