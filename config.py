"""
Centralized configuration — all settings loaded from .env
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# ─── Paths ───
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "wg_apply.db"
BROWSER_PROFILE_DIR = BASE_DIR / "browser_profile"
BROWSER_PROFILE_DIR.mkdir(exist_ok=True)

# ─── WG-Gesucht Credentials ───
WG_EMAIL = os.getenv("WG_EMAIL", "")
WG_PASSWORD = os.getenv("WG_PASSWORD", "")

# ─── LLM Provider ───
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "anthropic")  # "anthropic", "openai", or "gemini"

# Anthropic
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-5")
SCORING_MODEL = os.getenv("SCORING_MODEL", "claude-haiku-4-5")

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o")

# Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.0-flash")

# ─── CAPTCHA ───
TWO_CAPTCHA_KEY = os.getenv("TWO_CAPTCHA_KEY", "")

# ─── App Settings ───
DRY_RUN = os.getenv("DRY_RUN", "true").lower() in ("true", "1", "yes")
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# ─── Server ───
HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8000"))

# ─── Database URL ───
DATABASE_URL = f"sqlite+aiosqlite:///{DB_PATH}"

# ─── User Agent ───
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/128.0.0.0 Safari/537.36"
)

# ─── Supported Models (for frontend dropdown) ───
SUPPORTED_MODELS = {
    "anthropic": [
        "claude-sonnet-4-5",
        "claude-haiku-4-5",
        "claude-opus-4-5",
    ],
    "openai": [
        "gpt-4o",
        "gpt-4o-mini",
    ],
    "gemini": [
        "gemini-3.0-flash",
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-1.5-flash",
    ],
}


def get_runtime_config():
    """Return current config as dict — used by API routes to allow runtime changes."""
    return {
        "llm_provider": LLM_PROVIDER,
        "anthropic_model": ANTHROPIC_MODEL,
        "openai_model": OPENAI_MODEL,
        "gemini_model": GEMINI_MODEL,
        "scoring_model": SCORING_MODEL,
        "dry_run": DRY_RUN,
        "supported_models": SUPPORTED_MODELS,
    }


def update_runtime_config(updates: dict):
    """Update config values at runtime (module-level globals)."""
    global LLM_PROVIDER, ANTHROPIC_MODEL, OPENAI_MODEL, GEMINI_MODEL, SCORING_MODEL, DRY_RUN
    if "llm_provider" in updates:
        LLM_PROVIDER = updates["llm_provider"]
    if "anthropic_model" in updates:
        ANTHROPIC_MODEL = updates["anthropic_model"]
    if "openai_model" in updates:
        OPENAI_MODEL = updates["openai_model"]
    if "gemini_model" in updates:
        GEMINI_MODEL = updates["gemini_model"]
    if "scoring_model" in updates:
        SCORING_MODEL = updates["scoring_model"]
    if "dry_run" in updates:
        DRY_RUN = updates["dry_run"]
