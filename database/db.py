"""
Database initialization and session management (async SQLAlchemy).
"""
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from database.models import Base, UserProfile, SearchConfig
from config import DATABASE_URL

engine = create_async_engine(DATABASE_URL, echo=False)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db():
    """Create all tables and seed default rows."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Seed defaults if they don't exist
    async with async_session() as session:
        profile = await session.get(UserProfile, 1)
        if not profile:
            session.add(UserProfile(id=1))
        config = await session.get(SearchConfig, 1)
        if not config:
            session.add(SearchConfig(id=1))
        await session.commit()


async def get_session() -> AsyncSession:
    """Dependency for FastAPI routes."""
    async with async_session() as session:
        yield session
