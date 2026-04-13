import asyncio
import logging
from crawler.browser import login_to_wg_gesucht
from ai.llm_client import chat
import config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test")

async def test_all():
    print(f"=== TESTING GEMINI ({config.GEMINI_MODEL}) ===")
    config.LLM_PROVIDER = "gemini"
    try:
        response = chat(
            system_prompt="You are a helpful assistant.",
            user_prompt="Say 'Gemini is alive and working' and nothing else.",
            temperature=0.0,
            max_tokens=100
        )
        print(f"Gemini Response: {response}")
    except Exception as e:
        logger.error(f"Gemini test failed: {e}")

    print("\n=== TESTING CRAWLER LOGIN ===")
    try:
        # Note: if chromium is not installed, this will throw an error
        # "Executable doesn't exist at ..."
        success = await login_to_wg_gesucht()
        print(f"Crawler Login Success: {success}")
    except Exception as e:
        logger.error(f"Crawler login failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_all())
