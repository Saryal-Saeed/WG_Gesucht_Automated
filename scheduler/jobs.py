"""
APScheduler jobs for the polling loop.
Handles listing discovery, AI pipeline, and auto-sending.
"""
import asyncio
import logging
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy import select

from database.db import async_session
from database.models import Listing, Application, UserProfile, SearchConfig
from crawler.browser import login_to_wg_gesucht
from crawler.scraper import scrape_search_results, scrape_listing_detail
from crawler.sender import send_message
from ai.scorer import score_listing
from ai.analyser import analyse_listing
from ai.generator import generate_message

logger = logging.getLogger(__name__)

# Scheduler instance
scheduler = AsyncIOScheduler()

# State tracking
_is_running = False
_last_poll_time: datetime | None = None
_next_poll_time: datetime | None = None
_job_id = "wg_poll_job"


def get_crawler_status() -> dict:
    """Get current crawler status."""
    next_run = None
    if scheduler.running:
        job = scheduler.get_job(_job_id)
        if job and job.next_run_time:
            next_run = job.next_run_time.isoformat()

    return {
        "is_running": _is_running and scheduler.running,
        "last_poll_time": _last_poll_time.isoformat() if _last_poll_time else None,
        "next_poll_time": next_run,
    }


async def start_crawler():
    """Start the crawler polling loop."""
    global _is_running

    if _is_running and scheduler.running:
        logger.info("Crawler is already running")
        return

    # Get poll interval from config
    async with async_session() as session:
        config = await session.get(SearchConfig, 1)
        interval = config.poll_interval_minutes if config else 5

    # Login first
    logged_in = await login_to_wg_gesucht()
    if not logged_in:
        logger.warning("Login may have failed — crawler will start anyway, but check the browser")

    # Schedule the job
    if scheduler.get_job(_job_id):
        scheduler.remove_job(_job_id)

    scheduler.add_job(
        _poll_cycle,
        "interval",
        minutes=interval,
        id=_job_id,
        next_run_time=datetime.now(),  # Run immediately first time
    )

    if not scheduler.running:
        scheduler.start()

    _is_running = True
    logger.info(f"Crawler started — polling every {interval} minutes")


async def stop_crawler():
    """Stop the crawler polling loop."""
    global _is_running

    if scheduler.get_job(_job_id):
        scheduler.remove_job(_job_id)

    _is_running = False
    logger.info("Crawler stopped")


async def _poll_cycle():
    """One full poll cycle: scrape → score → analyse → generate → auto-send."""
    global _last_poll_time
    _last_poll_time = datetime.utcnow()
    logger.info("=" * 60)
    logger.info(f"Starting poll cycle at {_last_poll_time}")

    async with async_session() as session:
        # Load config
        search_cfg = await session.get(SearchConfig, 1)
        profile = await session.get(UserProfile, 1)

        if not search_cfg or not profile:
            logger.error("Missing search config or user profile — skipping cycle")
            return

        search_dict = search_cfg.to_dict()
        profile_dict = profile.to_dict()
        cities = search_dict.get("cities", ["berlin"])

        # Step 1: Discover new listings
        logger.info(f"Scraping listings for cities: {cities}")
        stubs = await scrape_search_results(cities)
        logger.info(f"Found {len(stubs)} listing stubs")

        new_count = 0
        for stub in stubs:
            # Check if already in DB
            existing = await session.execute(
                select(Listing).where(Listing.wg_id == stub["wg_id"])
            )
            if existing.scalar_one_or_none():
                continue

            # Apply basic filters
            if stub.get("price_warm") and search_dict.get("price_max"):
                if stub["price_warm"] > search_dict["price_max"]:
                    continue
            if stub.get("size_sqm") and search_dict.get("size_min"):
                if stub["size_sqm"] < search_dict["size_min"]:
                    continue

            # Scrape full details
            logger.info(f"Scraping details for: {stub['title'][:50]}...")
            detail = await scrape_listing_detail(stub["url"])

            # Create listing record
            listing = Listing(
                wg_id=stub["wg_id"],
                url=stub["url"],
                title=detail.get("title", stub.get("title", "")),
                district=detail.get("district", stub.get("district", "")),
                price_warm=detail.get("price_warm", stub.get("price_warm")),
                price_cold=detail.get("price_cold"),
                size_sqm=detail.get("size_sqm", stub.get("size_sqm")),
                available_from=detail.get("available_from", ""),
                furnished=detail.get("furnished", False),
                description_raw=detail.get("description_raw", ""),
                status="new",
            )
            session.add(listing)
            await session.flush()  # Get the ID
            new_count += 1

            # Step 2: Score the listing
            try:
                score_result = score_listing(listing.to_dict(), profile_dict, search_dict)
                listing.score = score_result["score"]
                listing.score_reasons = score_result["reasons"]
                listing.status = "scored"
                logger.info(f"  Score: {listing.score} — {score_result.get('reasons', [])[:2]}")

                # Skip low-scoring listings
                if listing.score < search_dict.get("skip_below", 65):
                    listing.status = "skipped"
                    logger.info(f"  Skipped (score {listing.score} < {search_dict.get('skip_below', 65)})")
                    await session.commit()
                    continue

            except Exception as e:
                logger.error(f"  Scoring failed: {e}")
                listing.status = "scored"
                listing.score = 50
                await session.commit()
                continue

            # Step 3: Analyse the listing
            try:
                analysis = analyse_listing(listing.description_raw)
                listing.ai_hooks = analysis.get("hooks", [])
                listing.ai_tone = analysis.get("tone", "warm")
                listing.ai_language = analysis.get("language", "de")

                # Override language if forced in config
                if search_dict.get("language_mode") in ("de", "en"):
                    listing.ai_language = search_dict["language_mode"]
                    analysis["language"] = search_dict["language_mode"]

            except Exception as e:
                logger.error(f"  Analysis failed: {e}")
                analysis = {"tone": "warm", "language": "de", "values": [], "hooks": [], "red_flags": []}

            # Step 4: Generate the message
            try:
                message = generate_message(profile_dict, analysis)
                logger.info(f"  Generated message ({len(message.split())} words)")

                # Save as application draft
                app = Application(
                    listing_id=listing.id,
                    message_draft=message,
                )
                session.add(app)
                listing.status = "ready"

            except Exception as e:
                logger.error(f"  Message generation failed: {e}")
                listing.status = "scored"
                await session.commit()
                continue

            # Step 5: Auto-send if score is high enough
            if listing.score >= search_dict.get("auto_send_above", 85):
                logger.info(f"  Auto-sending (score {listing.score} >= {search_dict.get('auto_send_above', 85)})")
                success = await send_message(listing.url, message)
                if success:
                    app.message_sent = message
                    app.sent_at = datetime.utcnow()
                    listing.status = "sent"
                    logger.info(f"  ✓ Message sent!")
                else:
                    logger.warning(f"  ✗ Message sending failed")

            await session.commit()

        logger.info(f"Poll cycle complete — {new_count} new listings processed")
        logger.info("=" * 60)


async def process_single_listing(listing_id: int, action: str = "approve") -> dict:
    """
    Process a single listing — either approve (send) or regenerate the message.
    """
    async with async_session() as session:
        listing = await session.get(Listing, listing_id)
        if not listing:
            return {"error": "Listing not found"}

        profile = await session.get(UserProfile, 1)
        profile_dict = profile.to_dict() if profile else {}

        if action == "regenerate":
            # Re-run analysis and generation
            analysis = analyse_listing(listing.description_raw)
            listing.ai_hooks = analysis.get("hooks", [])
            listing.ai_tone = analysis.get("tone", "warm")
            listing.ai_language = analysis.get("language", "de")

            message = generate_message(profile_dict, analysis)

            # Update or create application
            app_result = await session.execute(
                select(Application).where(Application.listing_id == listing.id)
            )
            app = app_result.scalar_one_or_none()
            if app:
                app.message_draft = message
            else:
                app = Application(listing_id=listing.id, message_draft=message)
                session.add(app)

            listing.status = "ready"
            await session.commit()
            return {"message": message, "status": "ready"}

        elif action == "approve":
            # Get the draft message
            app_result = await session.execute(
                select(Application).where(Application.listing_id == listing.id)
            )
            app = app_result.scalar_one_or_none()
            if not app or not app.message_draft:
                return {"error": "No draft message found"}

            success = await send_message(listing.url, app.message_draft)
            if success:
                app.message_sent = app.message_draft
                app.sent_at = datetime.utcnow()
                listing.status = "sent"
                await session.commit()
                return {"status": "sent"}
            else:
                return {"error": "Failed to send message"}

        elif action == "skip":
            listing.status = "skipped"
            await session.commit()
            return {"status": "skipped"}

        return {"error": f"Unknown action: {action}"}
