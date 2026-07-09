from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routes.checkout import router as checkout_router
from app.api.routes.events import router as events_router
from app.api.routes.health import router as health_router
from app.api.routes.holds import router as holds_router
from app.api.routes.locking import router as locking_router
from app.api.routes.users import router as users_router
from app.core.config import settings
from app.db.init_db import init_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    debug=settings.debug,
    lifespan=lifespan,
)

app.include_router(health_router)
app.include_router(users_router)
app.include_router(events_router)
app.include_router(holds_router)
app.include_router(checkout_router)
app.include_router(locking_router)


@app.get("/")
async def root() -> dict[str, str]:
    return {"message": "High-Concurrency Ticket System API", "status": "ready"}
