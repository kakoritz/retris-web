"""FastAPI dependency injectors."""
from typing import Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from .database import get_db
from .models import Player
from .auth import decode_token

bearer_scheme = HTTPBearer(auto_error=False)


async def get_current_player(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Player:
    """Required auth — raises 401 if not authenticated."""
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")
    try:
        payload = decode_token(credentials.credentials)
        player_id = int(payload["sub"].split(":")[1])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

    result = await db.execute(select(Player).where(Player.id == player_id, Player.is_active == True))
    player = result.scalar_one_or_none()
    if not player:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Player not found")
    return player


async def get_optional_player(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: AsyncSession = Depends(get_db),
) -> Optional[Player]:
    """Optional auth — returns None for guests."""
    if not credentials:
        return None
    try:
        payload = decode_token(credentials.credentials)
        player_id = int(payload["sub"].split(":")[1])
        result = await db.execute(select(Player).where(Player.id == player_id, Player.is_active == True))
        return result.scalar_one_or_none()
    except Exception:
        return None
