"""Pydantic request/response schemas."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field, field_validator
import re


# ── Auth ──────────────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    username:  str = Field(..., min_length=3, max_length=32)
    email:     str = Field(..., max_length=254)
    password:  str = Field(..., min_length=8, max_length=72)

    @field_validator("username")
    @classmethod
    def username_chars(cls, v: str) -> str:
        if not re.match(r"^[\w\- ]+$", v):
            raise ValueError("Username may only contain letters, numbers, spaces, hyphens, underscores")
        return v.strip()

    @field_validator("email")
    @classmethod
    def email_format(cls, v: str) -> str:
        if "@" not in v or "." not in v.split("@")[-1]:
            raise ValueError("Invalid email format")
        return v.lower().strip()


class LoginRequest(BaseModel):
    email:    str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type:   str = "bearer"
    username:     str
    player_id:    int


# ── Scores ───────────────────────────────────────────────────────────────────

class ScoreSubmit(BaseModel):
    score:      int   = Field(..., ge=0, le=100_000_000)
    level:      int   = Field(..., ge=1, le=50)
    lines:      int   = Field(..., ge=0, le=10_000)
    duration_s: float = Field(..., ge=0.0)


class LeaderboardEntry(BaseModel):
    rank:         int
    username:     str
    score:        int
    level:        int
    lines:        int
    duration_s:   float
    submitted_at: datetime

    class Config:
        from_attributes = True


class LeaderboardResponse(BaseModel):
    period:       str
    date_label:   str
    entries:      list[LeaderboardEntry]
    total_scores: int
    player_rank:  Optional[int]   = None
    player_score: Optional[int]   = None


# ── Player stats ──────────────────────────────────────────────────────────────

class PlayerStats(BaseModel):
    id:           int
    username:     str
    games_played: int
    best_score:   int
    created_at:   datetime

    class Config:
        from_attributes = True
