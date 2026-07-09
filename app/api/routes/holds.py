from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.event import Event
from app.models.seat import Seat
from app.models.seat_hold import SeatHold
from app.models.user import User

router = APIRouter(prefix="/holds", tags=["holds"])


@router.post("", response_model=dict)
async def create_hold(payload: dict, db: AsyncSession = Depends(get_db)) -> dict:
    user_id = payload.get("user_id")
    event_id = payload.get("event_id")
    seat_id = payload.get("seat_id")

    if not all([user_id, event_id, seat_id]):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id, event_id, and seat_id are required")

    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")

    event = await db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="event not found")

    seat = await db.get(Seat, seat_id)
    if seat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="seat not found")

    if seat.event_id != event_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="seat does not belong to the event")

    active_hold = await db.scalar(
        select(SeatHold)
        .where(SeatHold.seat_id == seat_id)
        .where(SeatHold.status == "active")
        .where(SeatHold.expires_at > datetime.now(timezone.utc))
    )
    if active_hold is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="seat already has an active hold")

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=10)
    hold = SeatHold(seat_id=seat_id, user_id=user_id, expires_at=expires_at, status="active")
    db.add(hold)
    await db.commit()
    await db.refresh(hold)

    return {
        "id": hold.id,
        "seat_id": hold.seat_id,
        "user_id": hold.user_id,
        "expires_at": hold.expires_at.isoformat(),
        "status": hold.status,
    }
