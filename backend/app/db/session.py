from sqlalchemy import URL, Engine
from sqlalchemy import create_engine as create_sync_engine_
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings


def database_url(settings: Settings, driver: str = "asyncpg") -> URL:
    return URL.create(
        f"postgresql+{driver}",
        username=settings.postgres_user,
        password=settings.postgres_password.get_secret_value(),
        host=settings.postgres_host,
        port=settings.postgres_port,
        database=settings.postgres_db,
    )


def create_engine(settings: Settings) -> AsyncEngine:
    return create_async_engine(database_url(settings), pool_pre_ping=True)


def create_sync_engine(settings: Settings) -> Engine:
    """Blocking engine (psycopg) for code that runs in worker threads or scripts: the engine's vector search."""
    return create_sync_engine_(database_url(settings, "psycopg"), pool_pre_ping=True)


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)
