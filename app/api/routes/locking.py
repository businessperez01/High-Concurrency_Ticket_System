from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.event import Event
from app.models.seat import Seat

router = APIRouter(prefix="/locking", tags=["locking"])


@router.post("/select-seat", response_model=dict)
async def select_seat(payload: dict, db: AsyncSession = Depends(get_db)) -> dict:
    event_id = payload.get("event_id")
    seat_id = payload.get("seat_id")

    if not all([event_id, seat_id]):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="event_id and seat_id are required")

    event = await db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="event not found")

    dialect_name = db.get_bind().dialect.name
    stmt = select(Seat).where(Seat.id == seat_id, Seat.event_id == event_id)
    if dialect_name == "postgresql":
        stmt = stmt.with_for_update(skip_locked=True)

    result = await db.execute(stmt)
    seat = result.scalar_one_or_none()

    if seat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="seat not found")

    if seat.status != "available":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="seat is no longer available")

    seat.status = "selected"
    await db.commit()

    return {
        "event_id": event_id,
        "seat_id": seat_id,
        "status": "selected",
    }
