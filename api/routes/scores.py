"""POST /api/scores and GET /api/scores/leaderboard."""
import os
from datetime import datetime, timezone, date, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, desc, text

from ..database import get_db
from ..models import Player, Score
from ..schemas import ScoreSubmit, LeaderboardResponse, LeaderboardEntry
from ..deps import get_current_player, get_optional_player

router = APIRouter(prefix="/api/scores", tags=["scores"])

GAME_VERSION = os.getenv("GAME_VERSION", "3.0.0")

# ── Score validation ──────────────────────────────────────────────────────────
# Max theoretical score per level (conservative upper bound based on game_constants.py)
# RETRIS (4 lines) = 1200 * (level+1) per clear, max ~30 clears at high level
_MAX_SCORE_PER_LEVEL = {i: 1200 * (i + 1) * 50 for i in range(1, 51)}   # generous cap

def _validate_score(score: int, level: int, lines: int) -> bool:
    if score == 0:
        return True
    theoretical_max = _MAX_SCORE_PER_LEVEL.get(level, 10_000_000)
    return score <= theoretical_max


def _period_strings(dt: datetime) -> tuple[str, str, str]:
    """Return (period_day, period_week, period_month) for a UTC datetime."""
    d = dt.date()
    # ISO week: 2026-W22
    iso = d.isocalendar()
    week_str = f"{iso[0]}-W{iso[1]:02d}"
    return d.isoformat(), week_str, d.strftime("%Y-%m")


# ── Submit score ──────────────────────────────────────────────────────────────

@router.post("", status_code=201)
async def submit_score(
    body: ScoreSubmit,
    db:   AsyncSession = Depends(get_db),
    player: Player = Depends(get_current_player),
):
    if not _validate_score(body.score, body.level, body.lines):
        raise HTTPException(status_code=422, detail="Score fails validation check")

    now = datetime.now(timezone.utc)
    day, week, month = _period_strings(now)

    score = Score(
        player_id=player.id,
        score=body.score,
        level=body.level,
        lines=body.lines,
        duration_s=body.duration_s,
        game_version=GAME_VERSION,
        submitted_at=now,
        period_day=day,
        period_week=week,
        period_month=month,
    )
    db.add(score)

    # Update player summary
    player.games_played += 1
    if body.score > player.best_score:
        player.best_score = body.score

    await db.commit()
    return {"id": score.id, "rank": None}   # rank computed lazily by leaderboard endpoint


# ── Leaderboard ───────────────────────────────────────────────────────────────

def _period_filter(period: str) -> tuple[Optional[str], str]:
    """Return (column_name, current_value) for the requested period."""
    now = datetime.now(timezone.utc)
    if period == "daily":
        return "period_day", now.date().isoformat()
    if period == "weekly":
        iso = now.date().isocalendar()
        return "period_week", f"{iso[0]}-W{iso[1]:02d}"
    if period == "monthly":
        return "period_month", now.strftime("%Y-%m")
    return None, ""   # all-time: no filter


@router.get("/leaderboard", response_model=LeaderboardResponse)
async def leaderboard(
    period: str = "daily",
    limit:  int = 100,
    db:     AsyncSession = Depends(get_db),
    current_player: Optional[Player] = Depends(get_optional_player),
):
    if period not in ("daily", "weekly", "monthly", "alltime"):
        raise HTTPException(status_code=400, detail="period must be daily/weekly/monthly/alltime")
    limit = min(max(limit, 1), 100)

    col, val = _period_filter(period)

    # Build base query — best score per player in the period
    if col:
        base = (
            select(
                Score.player_id,
                func.max(Score.score).label("best"),
            )
            .where(getattr(Score, col) == val)
            .group_by(Score.player_id)
            .subquery()
        )
    else:
        base = (
            select(Score.player_id, func.max(Score.score).label("best"))
            .group_by(Score.player_id)
            .subquery()
        )

    # Join to get full score row for the best score per player
    if col:
        score_q = (
            select(Score, Player.username)
            .join(Player, Player.id == Score.player_id)
            .join(base, (base.c.player_id == Score.player_id) & (base.c.best == Score.score))
            .where(getattr(Score, col) == val)
            .order_by(desc(Score.score))
            .limit(limit)
        )
    else:
        score_q = (
            select(Score, Player.username)
            .join(Player, Player.id == Score.player_id)
            .join(base, (base.c.player_id == Score.player_id) & (base.c.best == Score.score))
            .order_by(desc(Score.score))
            .limit(limit)
        )

    rows = (await db.execute(score_q)).all()

    entries = [
        LeaderboardEntry(
            rank=i + 1,
            username=row.username,
            score=row.Score.score,
            level=row.Score.level,
            lines=row.Score.lines,
            duration_s=row.Score.duration_s,
            submitted_at=row.Score.submitted_at,
        )
        for i, row in enumerate(rows)
    ]

    # Total unique players in this period
    if col:
        count_q = select(func.count(func.distinct(Score.player_id))).where(
            getattr(Score, col) == val
        )
    else:
        count_q = select(func.count(func.distinct(Score.player_id)))
    total = (await db.execute(count_q)).scalar_one()

    # Current player's rank and score
    player_rank = player_score = None
    if current_player:
        if col:
            pr_q = (
                select(func.max(Score.score))
                .where(Score.player_id == current_player.id, getattr(Score, col) == val)
            )
        else:
            pr_q = select(func.max(Score.score)).where(Score.player_id == current_player.id)
        player_score = (await db.execute(pr_q)).scalar_one_or_none()

        if player_score is not None:
            # Count players with a better score
            if col:
                rank_q = (
                    select(func.count())
                    .select_from(
                        select(Score.player_id)
                        .where(getattr(Score, col) == val)
                        .group_by(Score.player_id)
                        .having(func.max(Score.score) > player_score)
                        .subquery()
                    )
                )
            else:
                rank_q = (
                    select(func.count())
                    .select_from(
                        select(Score.player_id)
                        .group_by(Score.player_id)
                        .having(func.max(Score.score) > player_score)
                        .subquery()
                    )
                )
            better = (await db.execute(rank_q)).scalar_one()
            player_rank = better + 1

    now = datetime.now(timezone.utc)
    date_labels = {
        "daily": now.strftime("%B %d, %Y"),
        "weekly": f"Week {now.isocalendar()[1]}, {now.year}",
        "monthly": now.strftime("%B %Y"),
        "alltime": "All Time",
    }

    return LeaderboardResponse(
        period=period,
        date_label=date_labels[period],
        entries=entries,
        total_scores=total,
        player_rank=player_rank,
        player_score=player_score,
    )
