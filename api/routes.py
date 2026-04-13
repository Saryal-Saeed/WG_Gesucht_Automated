"""
FastAPI routes for the dashboard API.
"""
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func, desc
from sqlalchemy.ext.asyncio import AsyncSession

from database.db import get_session
from database.models import Listing, Application, UserProfile, SearchConfig
from scheduler.jobs import (
    start_crawler, stop_crawler, get_crawler_status, process_single_listing
)
import config

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api")


# ─── Listings ───

@router.get("/listings")
async def get_listings(
    status: str = Query(None),
    limit: int = Query(50),
    offset: int = Query(0),
    session: AsyncSession = Depends(get_session),
):
    query = select(Listing).order_by(desc(Listing.discovered_at))
    if status:
        query = query.where(Listing.status == status)
    query = query.limit(limit).offset(offset)

    result = await session.execute(query)
    listings = result.scalars().all()

    # Get total count
    count_query = select(func.count(Listing.id))
    if status:
        count_query = count_query.where(Listing.status == status)
    total = (await session.execute(count_query)).scalar()

    return {
        "listings": [l.to_dict() for l in listings],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/listings/{listing_id}")
async def get_listing(listing_id: int, session: AsyncSession = Depends(get_session)):
    listing = await session.get(Listing, listing_id)
    if not listing:
        return {"error": "Not found"}, 404

    # Get application if exists
    app_result = await session.execute(
        select(Application).where(Application.listing_id == listing_id)
    )
    app = app_result.scalar_one_or_none()

    return {
        "listing": listing.to_dict(),
        "application": app.to_dict() if app else None,
    }


@router.post("/listings/{listing_id}/approve")
async def approve_listing(listing_id: int):
    result = await process_single_listing(listing_id, "approve")
    return result


@router.post("/listings/{listing_id}/skip")
async def skip_listing(listing_id: int, session: AsyncSession = Depends(get_session)):
    listing = await session.get(Listing, listing_id)
    if not listing:
        return {"error": "Not found"}
    listing.status = "skipped"
    await session.commit()
    return {"status": "skipped"}


@router.post("/listings/{listing_id}/regenerate")
async def regenerate_listing(listing_id: int):
    result = await process_single_listing(listing_id, "regenerate")
    return result


# ─── Applications ───

@router.get("/applications")
async def get_applications(
    limit: int = Query(50),
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(
        select(Application)
        .where(Application.sent_at.isnot(None))
        .order_by(desc(Application.sent_at))
        .limit(limit)
    )
    apps = result.scalars().all()
    return {"applications": [a.to_dict() for a in apps]}


# ─── Stats ───

@router.get("/stats")
async def get_stats(session: AsyncSession = Depends(get_session)):
    total = (await session.execute(select(func.count(Listing.id)))).scalar() or 0
    new = (await session.execute(
        select(func.count(Listing.id)).where(Listing.status == "new")
    )).scalar() or 0
    scored = (await session.execute(
        select(func.count(Listing.id)).where(Listing.status == "scored")
    )).scalar() or 0
    ready = (await session.execute(
        select(func.count(Listing.id)).where(Listing.status == "ready")
    )).scalar() or 0
    sent = (await session.execute(
        select(func.count(Listing.id)).where(Listing.status == "sent")
    )).scalar() or 0
    skipped = (await session.execute(
        select(func.count(Listing.id)).where(Listing.status == "skipped")
    )).scalar() or 0
    replied = (await session.execute(
        select(func.count(Listing.id)).where(Listing.status == "replied")
    )).scalar() or 0

    # Response rate
    total_sent = (await session.execute(
        select(func.count(Application.id)).where(Application.sent_at.isnot(None))
    )).scalar() or 0
    total_replied = (await session.execute(
        select(func.count(Application.id)).where(Application.response_received == True)
    )).scalar() or 0
    response_rate = round((total_replied / total_sent * 100) if total_sent > 0 else 0, 1)

    # Average score
    avg_score = (await session.execute(
        select(func.avg(Listing.score)).where(Listing.score > 0)
    )).scalar() or 0

    return {
        "total_listings": total,
        "new": new,
        "scored": scored,
        "ready": ready,
        "sent": sent,
        "skipped": skipped,
        "replied": replied,
        "total_sent": total_sent,
        "total_replied": total_replied,
        "response_rate": response_rate,
        "avg_score": round(avg_score, 1),
    }


# ─── Profile ───

@router.get("/profile")
async def get_profile(session: AsyncSession = Depends(get_session)):
    profile = await session.get(UserProfile, 1)
    return profile.to_dict() if profile else {}


@router.post("/profile")
async def update_profile(data: dict, session: AsyncSession = Depends(get_session)):
    profile = await session.get(UserProfile, 1)
    if not profile:
        profile = UserProfile(id=1)
        session.add(profile)

    updatable = [
        "name", "age", "occupation", "about_me", "hobbies",
        "lifestyle", "languages", "move_in_date", "budget_min",
        "budget_max", "has_schufa", "has_income_proof", "has_id",
    ]
    for key in updatable:
        if key in data:
            setattr(profile, key, data[key])

    profile.updated_at = datetime.utcnow()
    await session.commit()
    return profile.to_dict()


# ─── Search Config ───

@router.get("/config")
async def get_config(session: AsyncSession = Depends(get_session)):
    cfg = await session.get(SearchConfig, 1)
    cfg_dict = cfg.to_dict() if cfg else {}
    # Merge runtime LLM config
    cfg_dict.update(config.get_runtime_config())
    return cfg_dict


@router.post("/config")
async def update_config(data: dict, session: AsyncSession = Depends(get_session)):
    cfg = await session.get(SearchConfig, 1)
    if not cfg:
        cfg = SearchConfig(id=1)
        session.add(cfg)

    db_fields = [
        "cities", "districts", "price_min", "price_max", "size_min",
        "furnished_only", "auto_send_above", "skip_below",
        "poll_interval_minutes", "language_mode",
    ]
    for key in db_fields:
        if key in data:
            setattr(cfg, key, data[key])

    await session.commit()

    # Update runtime LLM config
    runtime_fields = ["llm_provider", "anthropic_model", "openai_model", "gemini_model", "scoring_model", "dry_run"]
    runtime_updates = {k: data[k] for k in runtime_fields if k in data}
    if runtime_updates:
        config.update_runtime_config(runtime_updates)

    result = cfg.to_dict()
    result.update(config.get_runtime_config())
    return result


# ─── Crawler Control ───

@router.post("/crawler/start")
async def api_start_crawler():
    try:
        await start_crawler()
        return {"status": "started", **get_crawler_status()}
    except Exception as e:
        logger.error(f"Failed to start crawler: {e}")
        return {"error": str(e)}


@router.post("/crawler/stop")
async def api_stop_crawler():
    await stop_crawler()
    return {"status": "stopped", **get_crawler_status()}


@router.get("/crawler/status")
async def api_crawler_status():
    return get_crawler_status()
