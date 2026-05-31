"""Score and leaderboard endpoint tests."""
import pytest


@pytest.mark.asyncio
async def test_submit_score_authenticated(auth_client):
    resp = await auth_client.post("/api/scores", json={
        "score": 50000, "level": 5, "lines": 40, "duration_s": 300.0
    })
    assert resp.status_code == 201


@pytest.mark.asyncio
async def test_submit_score_unauthenticated(client):
    resp = await client.post("/api/scores", json={
        "score": 50000, "level": 5, "lines": 40, "duration_s": 300.0
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_leaderboard_periods(client):
    for period in ("daily", "weekly", "monthly", "alltime"):
        resp = await client.get(f"/api/scores/leaderboard?period={period}")
        assert resp.status_code == 200
        data = resp.json()
        assert "entries" in data
        assert "period" in data


@pytest.mark.asyncio
async def test_leaderboard_invalid_period(client):
    resp = await client.get("/api/scores/leaderboard?period=invalid")
    assert resp.status_code == 400


@pytest.mark.asyncio
async def test_leaderboard_order(auth_client):
    """Verify leaderboard is sorted descending by score."""
    for score in (100, 300, 200):
        await auth_client.post("/api/scores", json={
            "score": score, "level": 1, "lines": 10, "duration_s": 60.0
        })
    resp = await auth_client.get("/api/scores/leaderboard?period=alltime")
    entries = resp.json()["entries"]
    scores = [e["score"] for e in entries]
    assert scores == sorted(scores, reverse=True)


@pytest.mark.asyncio
async def test_leaderboard_player_rank(auth_client):
    """Player rank appears in response when authenticated after submitting a score."""
    await auth_client.post("/api/scores", json={
        "score": 999, "level": 1, "lines": 5, "duration_s": 30.0
    })
    resp = await auth_client.get("/api/scores/leaderboard?period=alltime")
    data = resp.json()
    assert data["player_rank"] is not None
    assert data["player_score"] == 999
