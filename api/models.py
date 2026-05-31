"""SQLAlchemy ORM models."""
from datetime import datetime, date
from typing import Optional

from sqlalchemy import Integer, String, Boolean, DateTime, Date, Float, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class Player(Base):
    __tablename__ = "players"

    id:           Mapped[int]  = mapped_column(Integer, primary_key=True)
    username:     Mapped[str]  = mapped_column(String(32), unique=True, nullable=False, index=True)
    email_hash:   Mapped[str]  = mapped_column(String(64), unique=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    created_at:   Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False)
    games_played: Mapped[int]  = mapped_column(Integer, default=0, nullable=False)
    best_score:   Mapped[int]  = mapped_column(Integer, default=0, nullable=False)
    is_active:    Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    scores: Mapped[list["Score"]] = relationship("Score", back_populates="player")


class Score(Base):
    __tablename__ = "scores"

    id:           Mapped[int]   = mapped_column(Integer, primary_key=True)
    player_id:    Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("players.id", ondelete="SET NULL"), nullable=True, index=True
    )
    score:        Mapped[int]   = mapped_column(Integer, nullable=False, index=True)
    level:        Mapped[int]   = mapped_column(Integer, nullable=False)
    lines:        Mapped[int]   = mapped_column(Integer, nullable=False)
    duration_s:   Mapped[float] = mapped_column(Float, nullable=False)
    game_version: Mapped[str]   = mapped_column(String(16), default="3.0.0", nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(DateTime, default=func.now(), nullable=False, index=True)
    # Period columns computed at insert time (dialect-neutral approach)
    period_day:   Mapped[Optional[str]] = mapped_column(String(10), nullable=True, index=True)   # YYYY-MM-DD
    period_week:  Mapped[Optional[str]] = mapped_column(String(8),  nullable=True, index=True)   # YYYY-Www
    period_month: Mapped[Optional[str]] = mapped_column(String(7),  nullable=True, index=True)   # YYYY-MM

    player: Mapped[Optional[Player]] = relationship("Player", back_populates="scores")
