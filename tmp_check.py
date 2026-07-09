import asyncio
import importlib
import os
import tempfile

from app.core import config as cfg
from app.db import base as base
from app.db import init_db as init_db_module


tmp = tempfile.mkdtemp()
os.environ['DATABASE_URL'] = f"sqlite+aiosqlite:///{os.path.join(tmp, 'test.db')}"

importlib.reload(cfg)
importlib.reload(base)
importlib.reload(init_db_module)

print(base.engine.url)
asyncio.run(init_db_module.init_db())
print('created')

async def main() -> None:
    async with base.AsyncSessionLocal() as session:
        from app.models.event import Event

        event = Event(title='x', description='y', starts_at='2026-01-01T00:00:00+00:00')
        session.add(event)
        await session.commit()
        print('insert ok')

asyncio.run(main())
