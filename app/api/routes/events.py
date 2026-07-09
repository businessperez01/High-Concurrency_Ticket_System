from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.event import Event
from app.models.seat import Seat

router = APIRouter(prefix="/events", tags=["events"])


class EventCreatePayload:
    pass


@router.post("", response_model=dict)
async def create_event(payload: dict, db: AsyncSession = Depends(get_db)) -> dict:
    title = payload.get("title")
    starts_at = payload.get("starts_at")
    if not title or not starts_at:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="title and starts_at are required")

    event = Event(
        title=title,
        description=payload.get("description"),
        starts_at=datetime.fromisoformat(starts_at.replace("Z", "+00:00")),
        venue=payload.get("venue"),
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)
    return {
        "id": event.id,
        "title": event.title,
        "description": event.description,
        "starts_at": event.starts_at.isoformat(),
        "venue": event.venue,
    }


@router.get("", response_model=list[dict])
async def list_events(db: AsyncSession = Depends(get_db)) -> list[dict]:
    result = await db.scalars(select(Event).order_by(Event.starts_at.asc()))
    events = result.all()
    return [
        {
            "id": event.id,
            "title": event.title,
            "description": event.description,
            "starts_at": event.starts_at.isoformat(),
            "venue": event.venue,
        }
        for event in events
    ]


@router.post("/{event_id}/seats", response_model=dict, status_code=201)
async def add_seat(event_id: int, payload: dict, db: AsyncSession = Depends(get_db)) -> dict:
    event = await db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="event not found")

    section = payload.get("section")
    row_label = payload.get("row_label")
    seat_number = payload.get("seat_number")
    price_cents = payload.get("price_cents")
    if not all([section, row_label, seat_number is not None, price_cents is not None]):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="section, row_label, seat_number, and price_cents are required")

    seat = Seat(
        event_id=event_id,
        section=str(section),
        row_label=str(row_label),
        seat_number=int(seat_number),
        price_cents=int(price_cents),
        status="available",
    )
    db.add(seat)
    await db.commit()
    await db.refresh(seat)
    return {
        "id": seat.id,
        "event_id": seat.event_id,
        "section": seat.section,
        "row_label": seat.row_label,
        "seat_number": seat.seat_number,
        "price_cents": seat.price_cents,
        "status": seat.status,
    }


@router.get("/{event_id}/seats", response_model=list[dict])
async def list_event_seats(event_id: int, db: AsyncSession = Depends(get_db)) -> list[dict]:
    event = await db.get(Event, event_id)
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="event not found")

    result = await db.scalars(select(Seat).where(Seat.event_id == event_id).order_by(Seat.section.asc(), Seat.row_label.asc(), Seat.seat_number.asc()))
    seats = result.all()
    return [
        {
            "id": seat.id,
            "section": seat.section,
            "row_label": seat.row_label,
            "seat_number": seat.seat_number,
            "price_cents": seat.price_cents,
            "status": seat.status,
        }
        for seat in seats
    ]
