"""
LLM provider abstraction — routes to Anthropic or OpenAI transparently.
The rest of the codebase never needs to know which provider is active.
"""
import json
import logging
import config

logger = logging.getLogger(__name__)

# Lazy-loaded clients
_anthropic_client = None
_openai_client = None
_gemini_client = None


def _get_anthropic_client():
    global _anthropic_client
    if _anthropic_client is None:
        import anthropic
        _anthropic_client = anthropic.Anthropic(api_key=config.ANTHROPIC_API_KEY)
    return _anthropic_client


def _get_openai_client():
    global _openai_client
    if _openai_client is None:
        import openai
        _openai_client = openai.OpenAI(api_key=config.OPENAI_API_KEY)
    return _openai_client


def _get_gemini_client():
    global _gemini_client
    if _gemini_client is None:
        from google import genai
        _gemini_client = genai.Client(api_key=config.GEMINI_API_KEY)
    return _gemini_client


def chat(
    system_prompt: str,
    user_prompt: str,
    model_override: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 1024,
) -> str:
    """
    Send a chat completion request to the active LLM provider.
    
    Args:
        system_prompt: System message setting the LLM's behaviour
        user_prompt: User message with the actual request
        model_override: Override the default model (e.g. use scoring model)
        temperature: Sampling temperature
        max_tokens: Maximum response tokens
        
    Returns:
        The LLM's text response
    """
    provider = config.LLM_PROVIDER

    if provider == "anthropic":
        return _call_anthropic(system_prompt, user_prompt, model_override, temperature, max_tokens)
    elif provider == "openai":
        return _call_openai(system_prompt, user_prompt, model_override, temperature, max_tokens)
    elif provider == "gemini":
        return _call_gemini(system_prompt, user_prompt, model_override, temperature, max_tokens)
    else:
        raise ValueError(f"Unknown LLM provider: {provider}")


def chat_json(
    system_prompt: str,
    user_prompt: str,
    model_override: str | None = None,
    temperature: float = 0.3,
    max_tokens: int = 1024,
) -> dict:
    """
    Like chat(), but parses the response as JSON.
    Falls back to empty dict on parse failure.
    """
    raw = chat(system_prompt, user_prompt, model_override, temperature, max_tokens)
    # Strip markdown code fences if present
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        lines = cleaned.split("\n")
        # Remove first and last lines (```json and ```)
        lines = [l for l in lines if not l.strip().startswith("```")]
        cleaned = "\n".join(lines)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        logger.error(f"Failed to parse LLM response as JSON: {raw[:200]}")
        return {}


def _call_anthropic(
    system_prompt: str,
    user_prompt: str,
    model_override: str | None,
    temperature: float,
    max_tokens: int,
) -> str:
    client = _get_anthropic_client()
    model = model_override or config.ANTHROPIC_MODEL
    logger.info(f"Calling Anthropic model={model}")

    response = client.messages.create(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        system=system_prompt,
        messages=[{"role": "user", "content": user_prompt}],
    )
    return response.content[0].text


def _call_openai(
    system_prompt: str,
    user_prompt: str,
    model_override: str | None,
    temperature: float,
    max_tokens: int,
) -> str:
    client = _get_openai_client()
    model = model_override or config.OPENAI_MODEL
    logger.info(f"Calling OpenAI model={model}")

    response = client.chat.completions.create(
        model=model,
        max_tokens=max_tokens,
        temperature=temperature,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    )
    return response.choices[0].message.content


def _call_gemini(
    system_prompt: str,
    user_prompt: str,
    model_override: str | None,
    temperature: float,
    max_tokens: int,
) -> str:
    client = _get_gemini_client()
    model_name = model_override or config.GEMINI_MODEL
    logger.info(f"Calling Gemini model={model_name}")

    from google import genai

    response = client.models.generate_content(
        model=model_name,
        contents=user_prompt,
        config=genai.types.GenerateContentConfig(
            system_instruction=system_prompt,
            temperature=temperature,
            max_output_tokens=max_tokens,
        )
    )
    if not hasattr(response, "text") or response.text is None:
        logger.warning(f"Unexpected response object: {response}")
        return str(response)
    
    return response.text
