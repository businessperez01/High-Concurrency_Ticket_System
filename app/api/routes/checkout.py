import asyncio
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.booking import Booking
from app.models.event import Event
from app.models.seat import Seat
from app.models.seat_hold import SeatHold
from app.models.ticket_item import TicketItem
from app.models.user import User

router = APIRouter(prefix="/checkout", tags=["checkout"])


@router.post("", response_model=dict)
async def checkout(payload: dict, db: AsyncSession = Depends(get_db)) -> dict:
    user_id = payload.get("user_id")
    event_id = payload.get("event_id")
    seat_id = payload.get("seat_id")
    hold_id = payload.get("hold_id")

    if not all([user_id, event_id, seat_id, hold_id]):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="user_id, event_id, seat_id, and hold_id are required")

    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="user not found")

    event = await db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="event not found")

    seat = await db.get(Seat, seat_id)
    if seat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="seat not found")

    hold = await db.get(SeatHold, hold_id)
    if hold is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="hold not found")

    if hold.user_id != user_id or hold.seat_id != seat_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="hold does not match the supplied user and seat")

    if hold.status != "active":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="hold is no longer active")

    expires_at = hold.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    now = datetime.now(timezone.utc)
    if expires_at <= now:
        hold.status = "expired"
        await db.commit()
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="hold has expired")

    await asyncio.sleep(0.05)

    booking = Booking(user_id=user_id, status="confirmed")
    db.add(booking)
    await db.flush()

    ticket_item = TicketItem(
        booking_id=booking.id,
        seat_id=seat_id,
        price_cents=seat.price_cents,
        status="issued",
    )
    db.add(ticket_item)

    hold.status = "consumed"
    seat.status = "booked"
    await db.commit()
    await db.refresh(booking)

    return {
        "id": booking.id,
        "user_id": booking.user_id,
        "seat_id": seat_id,
        "status": booking.status,
        "ticket_id": ticket_item.id,
    }
