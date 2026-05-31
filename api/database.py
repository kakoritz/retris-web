"""Database engine, session factory, and base model."""
import os
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


def _get_db_url() -> str:
    url = os.getenv("DATABASE_URL", "sqlite+aiosqlite:////home/kakoritz/.retris-web.db")
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    return url


# Deferred engine — created on first access so tests can set DATABASE_URL first
_engine = None
_session_factory = None


def get_engine():
    global _engine, _session_factory
    if _engine is None:
        url = _get_db_url()
        _engine = create_async_engine(
            url,
            echo=os.getenv("ENVIRONMENT") == "development",
        )
        _session_factory = async_sessionmaker(_engine, class_=AsyncSession, expire_on_commit=False)
    return _engine


def get_session_factory():
    get_engine()   # ensure initialized
    return _session_factory


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    factory = get_session_factory()
    async with factory() as session:
        yield session


async def create_tables():
    # Import models so they register with Base.metadata
    from . import models  # noqa: F401
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def drop_tables():
    engine = get_engine()
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


def reset_engine():
    """Call in tests after setting DATABASE_URL to force re-initialization."""
    global _engine, _session_factory
    _engine = None
    _session_factory = None
