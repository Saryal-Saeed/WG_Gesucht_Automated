"""
Step 1 — Scoring: Evaluate how well a listing matches user preferences.
Uses the fast/cheap model (haiku or gpt-4o-mini) for cost efficiency.
"""
import logging
from ai.llm_client import chat_json
import config

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a rental listing evaluator for someone searching for a flat in Germany.
Score how well a listing matches the user's preferences from 0 to 100.
Be strict. A score above 70 means genuinely good match. Above 85 means excellent.
Respond ONLY with valid JSON. No explanation outside the JSON.
Format: {"score": int, "reasons": [str], "dealbreakers": [str]}"""


def score_listing(listing: dict, profile: dict, search_cfg: dict) -> dict:
    """
    Score a listing against user preferences.
    
    Returns: {"score": int, "reasons": [...], "dealbreakers": [...]}
    """
    districts_str = ", ".join(search_cfg.get("districts", [])) or "Any"
    furnished_pref = "Furnished only" if search_cfg.get("furnished_only") else "No preference"

    user_prompt = f"""USER PREFERENCES:
- Budget max: {profile.get('budget_max', 'N/A')} EUR warm
- Preferred districts: {districts_str}
- Min size: {search_cfg.get('size_min', 10)} m²
- Move-in: {profile.get('move_in_date', 'Flexible')}
- Furnished preference: {furnished_pref}
- Lifestyle: {profile.get('lifestyle', 'N/A')}

LISTING:
Title: {listing.get('title', 'N/A')}
Rent: {listing.get('price_warm', 'N/A')} EUR warm
Size: {listing.get('size_sqm', 'N/A')} m²
District: {listing.get('district', 'N/A')}
Available: {listing.get('available_from', 'N/A')}
Furnished: {listing.get('furnished', False)}
Description: {listing.get('description_raw', 'N/A')[:1500]}

Score this listing 0–100. Dealbreakers (price over budget, wrong city, size too small) should result in a score below 25."""

    # Use the scoring model (cheap/fast)
    scoring_model = config.SCORING_MODEL
    result = chat_json(SYSTEM_PROMPT, user_prompt, model_override=scoring_model)

    if not result:
        logger.warning("Scorer returned empty result, defaulting to score=50")
        result = {"score": 50, "reasons": ["Could not evaluate"], "dealbreakers": []}

    return {
        "score": result.get("score", 50),
        "reasons": result.get("reasons", []),
        "dealbreakers": result.get("dealbreakers", []),
    }
