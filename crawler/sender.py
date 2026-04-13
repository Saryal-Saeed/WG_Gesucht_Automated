"""
Message sending via Playwright — navigates to the listing and submits the application.
"""
import asyncio
import random
import logging
from crawler.browser import get_page, check_for_captcha, handle_captcha
import config

logger = logging.getLogger(__name__)


async def send_message(listing_url: str, message: str) -> bool:
    """
    Send an application message to a WG-Gesucht listing.
    
    Args:
        listing_url: Full URL of the listing
        message: The message text to send
        
    Returns:
        True if the message was sent successfully
    """
    if config.DRY_RUN:
        logger.info(
            f"[DRY RUN] Would send message to {listing_url}:\n"
            f"{'─' * 50}\n{message}\n{'─' * 50}"
        )
        return True

    page = await get_page()

    try:
        # Navigate to the listing
        await page.goto(listing_url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(random.uniform(2, 4))

        # Check for CAPTCHA
        if await check_for_captcha(page):
            resolved = await handle_captcha(page)
            if not resolved:
                return False
            await page.goto(listing_url, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(2)

        # Look for the message/contact button
        contact_btn = page.locator(
            "a[href*='nachricht'], "
            "button:has-text('Nachricht'), "
            "a:has-text('Nachricht schreiben'), "
            "a:has-text('Kontakt'), "
            "#messager_button, "
            ".btn-contact"
        ).first

        if await contact_btn.is_visible(timeout=5000):
            await contact_btn.click()
            await asyncio.sleep(random.uniform(2, 3))
        else:
            logger.warning(f"Contact button not found for {listing_url}")
            return False

        # Find and fill the message textarea
        textarea = page.locator(
            "textarea[name='message'], "
            "textarea#message_input, "
            "textarea.message_input, "
            "textarea[name='nachricht_freitext'], "
            "textarea"
        ).first

        if not await textarea.is_visible(timeout=5000):
            logger.warning(f"Message textarea not found for {listing_url}")
            return False

        # Clear existing text and type message
        await textarea.fill("")
        await asyncio.sleep(0.5)

        # Type message character-by-character for realism (but faster)
        await textarea.fill(message)
        await asyncio.sleep(random.uniform(1, 2))

        # Click send
        send_btn = page.locator(
            "button[type='submit']:has-text('Nachricht senden'), "
            "input[type='submit'][value*='senden'], "
            "button:has-text('Senden'), "
            "button:has-text('Absenden'), "
            "#submit_message, "
            "button[type='submit']"
        ).first

        if await send_btn.is_visible(timeout=5000):
            await send_btn.click()
            await asyncio.sleep(3)

            # Check for success
            success_indicators = [
                page.locator("text=Nachricht wurde gesendet"),
                page.locator("text=erfolgreich"),
                page.locator("text=Message sent"),
                page.locator(".alert-success"),
            ]
            for indicator in success_indicators:
                try:
                    if await indicator.is_visible(timeout=3000):
                        logger.info(f"Message sent successfully to {listing_url}")
                        return True
                except Exception:
                    pass

            # If no explicit success indicator, assume success (common on WG-Gesucht)
            logger.info(f"Message submitted to {listing_url} (no explicit confirmation)")
            return True
        else:
            logger.warning(f"Send button not found for {listing_url}")
            return False

    except Exception as e:
        logger.error(f"Error sending message to {listing_url}: {e}")
        return False

    finally:
        await asyncio.sleep(random.uniform(5, 9))
