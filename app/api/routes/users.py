from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.models.user import User

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=dict, status_code=status.HTTP_201_CREATED)
async def create_user(payload: dict, db: AsyncSession = Depends(get_db)) -> dict:
    email = payload.get("email")
    full_name = payload.get("full_name")
    if not email or not full_name:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="email and full_name are required")

    existing = await db.scalar(select(User).where(User.email == email))
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="email already registered")

    user = User(email=email, full_name=full_name)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return {"id": user.id, "email": user.email, "full_name": user.full_name}


@router.get("", response_model=list[dict])
async def list_users(db: AsyncSession = Depends(get_db)) -> list[dict]:
    result = await db.scalars(select(User).order_by(User.id.asc()))
    return [{"id": u.id, "email": u.email, "full_name": u.full_name} for u in result.all()]
