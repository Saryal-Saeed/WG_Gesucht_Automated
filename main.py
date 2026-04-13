"""
WG-Gesucht Auto-Apply — FastAPI entry point.
"""
import sys
import asyncio

if sys.platform == 'win32':
    # Force uvicorn to use Proactor by replacing Selector policy before uvicorn is loaded
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    asyncio.WindowsSelectorEventLoopPolicy = asyncio.WindowsProactorEventLoopPolicy

import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pathlib import Path

from database.db import init_db
from api.routes import router
import config

# ─── Windows Playwright Fix ───
import platform
import asyncio
if platform.system() == "Windows":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

# ─── Logging Setup ───
logging.basicConfig(
    level=getattr(logging, config.LOG_LEVEL, logging.INFO),
    format="%(asctime)s │ %(levelname)-7s │ %(name)-20s │ %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("wg-apply")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events."""
    logger.info("🏠 WG-Gesucht Auto-Apply starting up...")
    await init_db()
    logger.info("✓ Database initialized")
    logger.info(f"✓ LLM Provider: {config.LLM_PROVIDER}")
    model = config.ANTHROPIC_MODEL if config.LLM_PROVIDER == 'anthropic' else (config.OPENAI_MODEL if config.LLM_PROVIDER == 'openai' else config.GEMINI_MODEL)
    logger.info(f"✓ Model: {model}")
    logger.info(f"✓ Dry Run: {config.DRY_RUN}")
    logger.info(f"✓ Dashboard: http://{config.HOST}:{config.PORT}")
    yield
    # Shutdown
    from crawler.browser import close_browser
    await close_browser()
    logger.info("Shut down complete")


app = FastAPI(
    title="WG-Gesucht Auto-Apply",
    description="Personal tool for automated WG-Gesucht applications",
    version="1.0.0",
    lifespan=lifespan,
)

# Include API routes
app.include_router(router)

# Serve frontend static files
frontend_dir = Path(__file__).parent / "frontend"
assets_dir = frontend_dir / "assets"
if assets_dir.exists():
    app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

@app.get("/{full_path:path}")
async def serve_frontend(full_path: str = ""):
    """Serve the dashboard SPA."""
    if full_path.startswith("api/"):
        return {"error": "Not found"}

    if full_path:
        file_path = frontend_dir / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(str(file_path))

    index_path = frontend_dir / "index.html"
    if index_path.exists():
        return FileResponse(str(index_path))
    return {"message": "WG-Gesucht Auto-Apply API is running. Frontend not found."}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=config.HOST, port=config.PORT, reload=True)
