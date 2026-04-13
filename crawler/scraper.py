"""
Listing discovery + detail extraction from WG-Gesucht.
Uses Playwright for page navigation and BeautifulSoup for parsing.
"""
import asyncio
import random
import re
import logging
from datetime import datetime
from bs4 import BeautifulSoup
from crawler.browser import get_page, check_for_captcha, handle_captcha

logger = logging.getLogger(__name__)

# WG-Gesucht city IDs (common cities)
CITY_IDS = {
    "berlin": 8,
    "munich": 90,
    "münchen": 90,
    "hamburg": 55,
    "frankfurt": 41,
    "cologne": 73,
    "köln": 73,
    "düsseldorf": 30,
    "stuttgart": 124,
    "leipzig": 77,
    "dresden": 27,
    "nuremberg": 96,
    "nürnberg": 96,
    "hannover": 57,
    "bonn": 13,
    "heidelberg": 59,
    "freiburg": 44,
    "dortmund": 26,
    "essen": 36,
    "bremen": 17,
    "mainz": 84,
    "potsdam": 103,
    "mannheim": 85,
    "augsburg": 2,
    "aachen": 1,
    "münster": 91,
    "karlsruhe": 68,
    "wiesbaden": 139,
    "darmstadt": 23,
    "regensburg": 104,
    "tübingen": 127,
    "erlangen": 35,
    "göttingen": 48,
    "konstanz": 72,
    "jena": 65,
    "rostock": 107,
    "kiel": 71,
    "lübeck": 82,
    "braunschweig": 16,
    "würzburg": 141,
}


def build_search_url(city: str, page_num: int = 0) -> str:
    """Build a WG-Gesucht search URL for flatshare rooms in a city."""
    city_id = CITY_IDS.get(city.lower(), 8)  # Default to Berlin
    city_slug = city.lower().replace("ü", "ue").replace("ö", "oe").replace("ä", "ae").replace("ß", "ss")
    # WG type: 0 = WG, 1 = 1-room apartment, 2 = apartment, 3 = house
    offset = page_num * 20
    return (
        f"https://www.wg-gesucht.de/wg-zimmer-in-{city_slug}.{city_id}.0.1.{offset}.html"
    )


async def scrape_search_results(cities: list[str]) -> list[dict]:
    """
    Scrape WG-Gesucht search results for all configured cities.
    Returns a list of listing stubs: {wg_id, url, title, price_warm, size_sqm, district}
    """
    page = await get_page()
    all_listings = []

    for city in cities:
        url = build_search_url(city)
        logger.info(f"Scraping search results for {city}: {url}")

        try:
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(random.uniform(2, 4))

            # Check for CAPTCHA
            if await check_for_captcha(page):
                resolved = await handle_captcha(page)
                if not resolved:
                    logger.error("CAPTCHA not resolved, skipping city")
                    continue
                await page.goto(url, wait_until="domcontentloaded", timeout=30000)
                await asyncio.sleep(2)

            html = await page.content()
            soup = BeautifulSoup(html, "lxml")

            # Parse listing cards
            listing_cards = soup.select("div.wgg_card.offer_list_item, div[id^='liste-details-ad']")

            if not listing_cards:
                # Try alternative selectors
                listing_cards = soup.select("div.offer_list_item")

            for card in listing_cards:
                try:
                    listing = _parse_listing_card(card, city)
                    if listing and listing.get("wg_id"):
                        all_listings.append(listing)
                except Exception as e:
                    logger.debug(f"Failed to parse listing card: {e}")

            logger.info(f"Found {len(listing_cards)} listings for {city}")

        except Exception as e:
            logger.error(f"Error scraping {city}: {e}")

        # Anti-detection delay
        await asyncio.sleep(random.uniform(5, 9))

    return all_listings


def _parse_listing_card(card, city: str) -> dict | None:
    """Parse a single listing card from search results."""
    # Extract listing ID from data attribute or link
    wg_id = card.get("data-id", "") or card.get("id", "").replace("liste-details-ad-", "")

    # Extract URL
    link = card.select_one("a[href*='.html']")
    if not link:
        return None
    href = link.get("href", "")
    if not href.startswith("http"):
        href = f"https://www.wg-gesucht.de/{href.lstrip('/')}"

    # Extract WG ID from URL if not found
    if not wg_id:
        match = re.search(r'\.(\d+)\.html', href)
        if match:
            wg_id = match.group(1)

    if not wg_id:
        return None

    # Extract title
    title_el = card.select_one("h3.truncate_title a, .headline-list-view a, .offer_list_item_title")
    title = title_el.get_text(strip=True) if title_el else ""

    # Extract price
    price_warm = _extract_price(card)

    # Extract size
    size_sqm = _extract_size(card)

    # Extract district
    district = _extract_district(card, city)

    return {
        "wg_id": str(wg_id),
        "url": href,
        "title": title,
        "price_warm": price_warm,
        "size_sqm": size_sqm,
        "district": district,
    }


def _extract_price(card) -> float | None:
    """Extract price from a listing card."""
    # Look for price in various formats
    price_el = card.select_one(".col-xs-3.text-right, .detail-size-price-wrapper .noprint b, span.detailansicht")
    if price_el:
        text = price_el.get_text(strip=True)
        match = re.search(r'(\d+)', text.replace(".", ""))
        if match:
            return float(match.group(1))

    # Fallback: search all text for EUR patterns
    full_text = card.get_text()
    match = re.search(r'(\d{2,4})\s*€', full_text)
    if match:
        return float(match.group(1))

    return None


def _extract_size(card) -> float | None:
    """Extract room/flat size in m²."""
    full_text = card.get_text()
    match = re.search(r'(\d{1,3})\s*m²', full_text)
    if match:
        return float(match.group(1))
    return None


def _extract_district(card, city: str) -> str:
    """Extract district/neighborhood from the listing card."""
    # Look for location info
    loc_el = card.select_one(".col-xs-11 span, .list-details-panel-inner .detail-size-price-wrapper")
    if loc_el:
        text = loc_el.get_text(strip=True)
        # Remove the city name to get just the district
        text = text.replace(city.title(), "").strip(" |,")
        if text:
            return text

    full_text = card.get_text()
    # Try to find a district pattern like "Berlin Mitte" or "München Schwabing"
    city_cap = city.title()
    match = re.search(rf'{city_cap}\s+(\w+)', full_text)
    if match:
        return match.group(1)

    return city.title()


async def scrape_listing_detail(url: str) -> dict:
    """
    Scrape a single listing's detail page for full information.
    Returns detailed listing data.
    """
    page = await get_page()

    try:
        await page.goto(url, wait_until="domcontentloaded", timeout=30000)
        await asyncio.sleep(random.uniform(2, 4))

        # Check for CAPTCHA
        if await check_for_captcha(page):
            resolved = await handle_captcha(page)
            if not resolved:
                return {}
            await page.goto(url, wait_until="domcontentloaded", timeout=30000)
            await asyncio.sleep(2)

        html = await page.content()
        soup = BeautifulSoup(html, "lxml")

        detail = {}

        # Title
        title_el = soup.select_one("h1.headline-title, h1#sltte, h1")
        detail["title"] = title_el.get_text(strip=True) if title_el else ""

        # Description - main ad text
        desc_el = soup.select_one(
            "#ad_description_text, "
            ".freitext, "
            "div[id*='freitext'], "
            "#ad-description-content, "
            ".section_panel_detail"
        )
        detail["description_raw"] = desc_el.get_text(strip=True) if desc_el else ""

        # If no description found, try to get all section panel texts
        if not detail["description_raw"]:
            panels = soup.select(".panel-body, .section_panel_detail")
            texts = [p.get_text(strip=True) for p in panels if len(p.get_text(strip=True)) > 50]
            detail["description_raw"] = "\n\n".join(texts[:3])

        # Price
        price_els = soup.select(".amount, .section_panel_detail b, span.noprint")
        for el in price_els:
            text = el.get_text(strip=True)
            if "€" in text or "EUR" in text:
                match = re.search(r'(\d+)', text.replace(".", ""))
                if match:
                    val = float(match.group(1))
                    if val > 0:
                        if "kalt" in el.parent.get_text().lower() if el.parent else "":
                            detail["price_cold"] = val
                        else:
                            detail["price_warm"] = val

        # Size
        full_text = soup.get_text()
        size_match = re.search(r'(\d{1,3})\s*m²', full_text)
        if size_match:
            detail["size_sqm"] = float(size_match.group(1))

        # Available from
        avail_match = re.search(r'(?:ab|frei ab|verfügbar ab|available from)[:\s]*(\d{1,2}\.\d{1,2}\.\d{4})', full_text, re.IGNORECASE)
        if avail_match:
            detail["available_from"] = avail_match.group(1)
        else:
            avail_match = re.search(r'(\d{1,2}\.\d{1,2}\.\d{4})', full_text)
            if avail_match:
                detail["available_from"] = avail_match.group(1)

        # Furnished
        detail["furnished"] = bool(re.search(r'(?:möbliert|furnished|Mobiliar)', full_text, re.IGNORECASE))

        # District
        loc_el = soup.select_one(".col-sm-4.mb10 a, .breadcrumb a:last-child, .headline-title-location")
        detail["district"] = loc_el.get_text(strip=True) if loc_el else ""

        return detail

    except Exception as e:
        logger.error(f"Error scraping detail page {url}: {e}")
        return {}

    finally:
        # Anti-detection delay
        await asyncio.sleep(random.uniform(5, 9))
