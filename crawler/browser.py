"""
Playwright browser setup, login, and session management.
Uses a persistent browser profile to avoid repeated logins.
"""
import asyncio
import logging
from pathlib import Path
from playwright.async_api import async_playwright, Browser, BrowserContext, Page
import config

logger = logging.getLogger(__name__)

# Module-level state
_playwright = None
_browser: Browser | None = None
_context: BrowserContext | None = None


async def get_browser_context() -> BrowserContext:
    """Get or create a persistent browser context."""
    global _playwright, _browser, _context

    if _context is not None:
        try:
            # Test if context is still alive via async call
            if not _context.pages:
                await _context.new_page()
            else:
                await _context.pages[0].evaluate("1")
            return _context
        except Exception:
            _context = None
            if _playwright is not None:
                try:
                    await _playwright.stop()
                except Exception:
                    pass
                _playwright = None

    if _playwright is None:
        _playwright = await async_playwright().start()

    profile_path = str(config.BROWSER_PROFILE_DIR)
    _context = await _playwright.chromium.launch_persistent_context(
        profile_path,
        headless=False,  # Visible for CAPTCHA solving
        user_agent=config.USER_AGENT,
        viewport={"width": 1366, "height": 768},
        locale="de-DE",
        timezone_id="Europe/Berlin",
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
        ],
    )

    logger.info("Browser context created with persistent profile")
    return _context


async def get_page() -> Page:
    """Get a page from the browser context."""
    ctx = await get_browser_context()
    if ctx.pages:
        return ctx.pages[0]
    return await ctx.new_page()


async def login_to_wg_gesucht() -> bool:
    """
    Login to WG-Gesucht using saved credentials.
    Returns True if login was successful or already logged in.
    """
    page = await get_page()

    try:
        # Navigate to the login page
        await page.goto("https://www.wg-gesucht.de/", wait_until="domcontentloaded")
        await asyncio.sleep(2)

        # Accept cookies if banner is present
        try:
            cookie_btn = page.locator("a.cmpboxbtn.cmpboxbtnyes.cmptxt_btn_yes")
            if await cookie_btn.is_visible(timeout=3000):
                await cookie_btn.click()
                await asyncio.sleep(1)
        except Exception:
            pass

        # Check if already logged in by looking for user menu
        try:
            user_menu = page.locator("[data-testid='user-menu'], .my_wg_gesucht_link, a[href*='mein-wg-gesucht']")
            if await user_menu.is_visible(timeout=3000):
                logger.info("Already logged in to WG-Gesucht")
                return True
        except Exception:
            pass

        # Click login button / navigate to login
        logger.info("Attempting to log in to WG-Gesucht...")
        await page.goto("https://www.wg-gesucht.de/mein-wg-gesucht.html", wait_until="domcontentloaded")
        await asyncio.sleep(2)

        # Fill in credentials
        email_input = page.locator("input[name='login_email_username'], #login_email_username").first
        password_input = page.locator("input[name='login_password'], #login_password").first

        await email_input.fill(config.WG_EMAIL)
        await asyncio.sleep(0.5)
        await password_input.fill(config.WG_PASSWORD)
        await asyncio.sleep(0.5)

        # Click submit
        submit_btn = page.locator("input[type='submit'][name='login'], #login_submit").first
        await submit_btn.click()
        await asyncio.sleep(3)

        # Verify login
        try:
            success = page.locator("a[href*='mein-wg-gesucht'], .my_wg_gesucht_link")
            if await success.is_visible(timeout=5000):
                logger.info("Successfully logged in to WG-Gesucht")
                return True
        except Exception:
            pass
        
        # If standard auto-login failed, wait up to 5 minutes for the user to log in manually
        logger.warning(
            "╔══════════════════════════════════════════════════════════╗\n"
            "║  Login blocked (likely CAPTCHA or Cloudflare).           ║\n"
            "║  Please solve it manually in the opened browser window!  ║\n"
            "╚══════════════════════════════════════════════════════════╝"
        )
        for _ in range(60):  # Wait up to 5 minutes
            await asyncio.sleep(5)
            try:
                success = page.locator("a[href*='mein-wg-gesucht'], .my_wg_gesucht_link")
                if await success.count() > 0 and await success.first.is_visible(timeout=1000):
                    logger.info("Successfully logged in to WG-Gesucht manually!")
                    return True
            except Exception:
                pass

        logger.error("Login failed and timeout reached.")
        return False

    except Exception as e:
        logger.error(f"Login failed: {e}")
        return False


async def close_browser():
    """Close browser and clean up."""
    global _playwright, _browser, _context
    try:
        if _context:
            await _context.close()
    except Exception:
        pass
    try:
        if _playwright:
            await _playwright.stop()
    except Exception:
        pass
    _context = None
    _browser = None
    _playwright = None
    logger.info("Browser closed")


async def check_for_captcha(page: Page) -> bool:
    """Check if a CAPTCHA is present on the page."""
    try:
        captcha_selectors = [
            "iframe[src*='recaptcha']",
            ".g-recaptcha",
            "#recaptcha",
            "iframe[src*='captcha']",
        ]
        for sel in captcha_selectors:
            if await page.locator(sel).count() > 0:
                return True
    except Exception:
        pass
    return False


async def handle_captcha(page: Page) -> bool:
    """
    Handle CAPTCHA — either solve via 2captcha API or pause for manual solving.
    Returns True if CAPTCHA was resolved.
    """
    if config.TWO_CAPTCHA_KEY:
        logger.info("Attempting to solve CAPTCHA via 2captcha...")
        try:
            return await _solve_captcha_2captcha(page)
        except Exception as e:
            logger.error(f"2captcha failed: {e}")

    # Manual fallback
    logger.warning(
        "╔══════════════════════════════════════════════════════════╗\n"
        "║  CAPTCHA detected — open the browser manually to       ║\n"
        "║  solve it, then the crawler will continue automatically ║\n"
        "╚══════════════════════════════════════════════════════════╝"
    )
    # Wait and re-check periodically
    for _ in range(60):  # Wait up to 5 minutes
        await asyncio.sleep(5)
        if not await check_for_captcha(page):
            logger.info("CAPTCHA appears to be solved!")
            return True

    logger.error("CAPTCHA was not solved within 5 minutes")
    return False


async def _solve_captcha_2captcha(page: Page) -> bool:
    """Attempt to solve reCAPTCHA using 2captcha API."""
    import httpx

    # Find the sitekey
    recaptcha_frame = page.locator("iframe[src*='recaptcha']")
    src = await recaptcha_frame.get_attribute("src")
    if not src or "k=" not in src:
        return False

    sitekey = src.split("k=")[1].split("&")[0]
    page_url = page.url

    # Submit to 2captcha
    async with httpx.AsyncClient() as client:
        # Request solve
        resp = await client.get(
            "https://2captcha.com/in.php",
            params={
                "key": config.TWO_CAPTCHA_KEY,
                "method": "userrecaptcha",
                "googlekey": sitekey,
                "pageurl": page_url,
                "json": 1,
            },
        )
        data = resp.json()
        if data.get("status") != 1:
            raise Exception(f"2captcha submission failed: {data}")

        task_id = data["request"]

        # Poll for result
        for _ in range(30):
            await asyncio.sleep(5)
            resp = await client.get(
                "https://2captcha.com/res.php",
                params={
                    "key": config.TWO_CAPTCHA_KEY,
                    "action": "get",
                    "id": task_id,
                    "json": 1,
                },
            )
            data = resp.json()
            if data.get("status") == 1:
                token = data["request"]
                # Inject the solved token
                await page.evaluate(
                    f"document.getElementById('g-recaptcha-response').innerHTML = '{token}';"
                )
                # Submit the form
                await page.evaluate("document.querySelector('form').submit();")
                await asyncio.sleep(3)
                return True
            elif "CAPCHA_NOT_READY" not in data.get("request", ""):
                raise Exception(f"2captcha error: {data}")

    return False
