"""GET /api/players/me and /api/players/{id}/stats."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from ..database import get_db
from ..models import Player
from ..schemas import PlayerStats
from ..deps import get_current_player

router = APIRouter(prefix="/api/players", tags=["players"])


@router.get("/me", response_model=PlayerStats)
async def get_me(player: Player = Depends(get_current_player)):
    return player


@router.get("/{player_id}", response_model=PlayerStats)
async def get_player(player_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Player).where(Player.id == player_id, Player.is_active == True)
    )
    player = result.scalar_one_or_none()
    if not player:
        raise HTTPException(status_code=404, detail="Player not found")
    return player
