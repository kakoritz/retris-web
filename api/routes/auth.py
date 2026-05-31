"""POST /api/auth/register and /api/auth/login."""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..database import get_db
from ..models import Player
from ..schemas import RegisterRequest, LoginRequest, TokenResponse
from ..auth import hash_email, hash_password, verify_password, create_access_token

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    email_h = hash_email(body.email)

    # Check uniqueness
    dup = await db.execute(
        select(Player).where(
            (Player.username == body.username) | (Player.email_hash == email_h)
        )
    )
    if dup.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Username or email already registered")

    player = Player(
        username=body.username,
        email_hash=email_h,
        password_hash=hash_password(body.password),
    )
    db.add(player)
    await db.commit()
    await db.refresh(player)

    token = create_access_token(player.id, player.username)
    return TokenResponse(access_token=token, username=player.username, player_id=player.id)


@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    email_h = hash_email(body.email)
    result = await db.execute(select(Player).where(Player.email_hash == email_h, Player.is_active == True))
    player = result.scalar_one_or_none()

    if not player or not verify_password(body.password, player.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token(player.id, player.username)
    return TokenResponse(access_token=token, username=player.username, player_id=player.id)
