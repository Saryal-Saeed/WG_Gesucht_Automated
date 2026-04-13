"""
Step 3 — Generator: Produce a warm, genuine, human-sounding application message.
Uses the best model (sonnet or gpt-4o) for quality output.
"""
import logging
from ai.llm_client import chat

logger = logging.getLogger(__name__)


def _build_system_prompt(language: str, tone: str) -> str:
    return f"""You are helping someone apply for a flat in Germany. Write a warm, genuine,
human-sounding application message.

Rules:
- Write in {language} (match the listing's detected language)
- Match the listing's tone: {tone}
- Length: 130–170 words. Never go over 180. Never go under 100.
- Reference 1–2 specific hooks from the listing to prove it's not a template
- Mention 1–2 genuine matches between the applicant and the flat
- Do NOT use hollow phrases: "I am very interested", "I would be a great fit",
  "I came across your listing", "I am reaching out"
- Sound like a real person writing a real message, not an AI
- End with a specific, friendly call to action (suggest viewing)
- Output ONLY the message body. No subject line. No preamble. No explanation."""


def generate_message(profile: dict, analysis: dict) -> str:
    """
    Generate a personalised application message.
    
    Args:
        profile: User profile dict
        analysis: Output from the analyser step
        
    Returns:
        The generated message text
    """
    language = analysis.get("language", "de")
    tone = analysis.get("tone", "warm")
    values = ", ".join(analysis.get("values", []))
    hooks = ", ".join(analysis.get("hooks", []))
    red_flags = ", ".join(analysis.get("red_flags", []))

    system_prompt = _build_system_prompt(language, tone)

    user_prompt = f"""APPLICANT:
Name: {profile.get('name', 'N/A')}
Age: {profile.get('age', 'N/A')}
Occupation: {profile.get('occupation', 'N/A')}
About: {profile.get('about_me', 'N/A')}
Hobbies: {profile.get('hobbies', 'N/A')}
Lifestyle: {profile.get('lifestyle', 'N/A')}
Languages: {profile.get('languages', 'N/A')}

LISTING ANALYSIS:
Tone: {tone}
Language: {language}
What they care about: {values}
Hooks to reference: {hooks}
Red flags to avoid: {red_flags}

Write the application message now."""

    message = chat(system_prompt, user_prompt, temperature=0.8)
    return message.strip()
