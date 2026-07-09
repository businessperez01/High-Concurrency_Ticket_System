from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import AsyncSession

from app.db import base as base_module


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with base_module.AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
