from collections.abc import AsyncGenerator

from sqlalchemy import URL
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import get_settings

_settings = get_settings()

engine: AsyncEngine = create_async_engine(
    URL.create(
        drivername="postgresql+asyncpg",
        username=_settings.db_user,
        password=_settings.db_password,
        host=_settings.db_host,
        port=_settings.db_port,
        database=_settings.db_name,
    ),
    connect_args={"server_settings": {"search_path": "public"}},
    pool_size=10,
    max_overflow=0,
    pool_pre_ping=True,
    echo=False,
)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session