"""Shared pytest fixtures for RETRIS web API tests."""
import os
import sys
import asyncio
import pathlib
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport

# Set test env BEFORE any api imports
TEST_DB = "/tmp/test_retris.db"
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{TEST_DB}"
os.environ["SECRET_KEY"]        = "test-secret-key-32-chars-minimum!"
os.environ["JWT_EXPIRE_HOURS"]  = "1"
os.environ["ENVIRONMENT"]       = "test"

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))

# Force fresh engine with test URL
from api.database import reset_engine
reset_engine()


@pytest.fixture(scope="session")
def event_loop():
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


@pytest_asyncio.fixture(scope="session", autouse=True)
async def db_session():
    """Create all tables once, drop after session."""
    from api.database import create_tables, drop_tables
    await create_tables()
    yield
    await drop_tables()
    pathlib.Path(TEST_DB).unlink(missing_ok=True)


@pytest_asyncio.fixture
async def client(db_session):
    from api.main import app
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def auth_client(client):
    """Fresh registered player per test."""
    import uuid
    uid = uuid.uuid4().hex[:8]
    resp = await client.post("/api/auth/register", json={
        "username": f"u{uid}",
        "email":    f"u{uid}@test.com",
        "password": "testpass123!",
    })
    assert resp.status_code == 201, f"Register failed: {resp.text}"
    client.headers["Authorization"] = f"Bearer {resp.json()['access_token']}"
    yield client
    del client.headers["Authorization"]
