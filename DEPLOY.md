# RETRIS Web Portal — Deployment Guide

## Local Development

```bash
cd /vscode/retris-web

# Create .env (if not exists)
cp .env.example .env
# Edit .env and set a real SECRET_KEY:
#   openssl rand -hex 32

# Start the server
export $(cat .env | xargs)
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn api.main:app --reload --port 8000
```

Open: http://localhost:8000

## Fly.io Deployment (first time)

```bash
# Install flyctl
curl -L https://fly.io/install.sh | sh

# Login
flyctl auth login   # opens browser

# Launch app (creates fly.toml, provisions infra)
cd /vscode/retris-web
flyctl launch --no-deploy --name retris-web --region iad

# Create persistent volume for SQLite
flyctl volumes create retris_data --size 1 --region iad

# Set production secrets
flyctl secrets set \
  SECRET_KEY=$(openssl rand -hex 32) \
  DATABASE_URL="sqlite+aiosqlite:////data/retris.db"

# Deploy
flyctl deploy
```

Live URL: https://retris-web.fly.dev

## Subsequent deploys

```bash
# After code changes:
flyctl deploy
```

## Migrating to PostgreSQL (when ready)

```bash
# Provision managed Postgres
flyctl postgres create --name retris-pg --region iad
flyctl postgres attach retris-pg --app retris-web

# Fly auto-sets DATABASE_URL to the postgres:// URL
# The api/database.py adapter converts it to postgresql+asyncpg://
flyctl deploy   # Alembic-style table creation happens at startup
```

## Environment Variables

| Variable | Required | Description |
|----------|----------|-------------|
| `DATABASE_URL` | Yes | SQLite or PostgreSQL connection string |
| `SECRET_KEY` | Yes | JWT signing key (32+ random bytes) |
| `JWT_EXPIRE_HOURS` | No | Token lifetime (default: 24) |
| `GAME_VERSION` | No | Version tag on submitted scores (default: 3.0.0) |
| `ENVIRONMENT` | No | Set to "development" for SQL echo logging |

## Running Tests

```bash
cd /vscode/retris-web
source .venv/bin/activate
pytest tests/ -q
# Expected: 12 passed
```
