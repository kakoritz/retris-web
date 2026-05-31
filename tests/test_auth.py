"""Auth endpoint tests."""
import pytest


@pytest.mark.asyncio
async def test_register_success(client):
    resp = await client.post("/api/auth/register", json={
        "username": "newplayer", "email": "new@retris.test", "password": "password123"
    })
    assert resp.status_code == 201
    data = resp.json()
    assert "access_token" in data
    assert data["username"] == "newplayer"


@pytest.mark.asyncio
async def test_register_duplicate_email(client):
    await client.post("/api/auth/register", json={
        "username": "player1", "email": "dup@retris.test", "password": "pass1234"
    })
    resp = await client.post("/api/auth/register", json={
        "username": "player2", "email": "dup@retris.test", "password": "pass1234"
    })
    assert resp.status_code == 409


@pytest.mark.asyncio
async def test_register_invalid_password_short(client):
    resp = await client.post("/api/auth/register", json={
        "username": "badpass", "email": "bad@retris.test", "password": "short"
    })
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_login_success(client):
    await client.post("/api/auth/register", json={
        "username": "logintest", "email": "login@retris.test", "password": "goodpass123"
    })
    resp = await client.post("/api/auth/login", json={
        "email": "login@retris.test", "password": "goodpass123"
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()


@pytest.mark.asyncio
async def test_login_wrong_password(client):
    resp = await client.post("/api/auth/login", json={
        "email": "login@retris.test", "password": "wrongpass"
    })
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_get_me(auth_client):
    resp = await auth_client.get("/api/players/me")
    assert resp.status_code == 200
    assert "username" in resp.json()   # uuid-based name varies per test
