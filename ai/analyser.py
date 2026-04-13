"""
Step 2 — Analyser: Extract listing tone, language, values, red flags, and hooks.
Uses the main model (sonnet or gpt-4o) for nuanced understanding.
"""
import logging
from ai.llm_client import chat_json

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are an expert at reading German rental listings and understanding what 
landlords and flatmates actually care about.
Respond ONLY with valid JSON. No text outside the JSON.
Format: {
  "tone": "formal" | "casual" | "warm",
  "language": "de" | "en",
  "values": [str],
  "red_flags": [str],
  "hooks": [str]
}
- values: what the lister actually cares about (e.g. cleanliness, cooking, quiet)
- red_flags: things they warn against (e.g. no parties, no smokers)
- hooks: specific unique details I can reference to sound genuine (not generic)"""


def analyse_listing(description: str) -> dict:
    """
    Analyse a listing description for tone, language, values, red flags, and hooks.
    
    Returns: {"tone": str, "language": str, "values": [...], "red_flags": [...], "hooks": [...]}
    """
    user_prompt = f"""Analyse this WG-Gesucht listing carefully:
---
{description[:3000]}
---
What does this landlord or WG actually care about?
What specific details could an applicant reference to stand out?"""

    result = chat_json(SYSTEM_PROMPT, user_prompt)

    if not result:
        logger.warning("Analyser returned empty result, using defaults")
        result = {
            "tone": "warm",
            "language": "de",
            "values": [],
            "red_flags": [],
            "hooks": [],
        }

    return {
        "tone": result.get("tone", "warm"),
        "language": result.get("language", "de"),
        "values": result.get("values", []),
        "red_flags": result.get("red_flags", []),
        "hooks": result.get("hooks", []),
    }
