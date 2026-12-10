from collections.abc import AsyncGenerator
from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db as _get_db


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Session per request. Re-exported here so tests override a stable name."""
    async for session in _get_db():
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_db)]