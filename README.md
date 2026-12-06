# Veltrix Markets — Multi-Market Trading Platform Foundation

A modular, scalable, dark-first multi-market trading platform foundation supporting Currencies/Forex, Cryptocurrencies, Commodities, Stocks, and Indices with strict **LIVE** vs. **OTC** data source separation and isolated **DEMO** / **REAL** account boundaries.

## Architecture Overview

```text
User Browser
  -> React + Vite + TypeScript + Tailwind CSS (frontend/)
  -> FastAPI REST API + WebSocket Manager (backend/)
  -> Service & Repository Layers
  -> MySQL 8+ (InnoDB) + Redis
  -> Isolated Market Data Provider Adapters
```

### Key Safeguards
- **Real-Money Trading Disabled by Default**: `REAL_TRADING_ENABLED=false` across configuration, database defaults, and UI. Real accounts remain locked until jurisdiction-specific legal review and authorization.
- **No Fabricated Market Data**: Unconfigured LIVE or OTC feeds report `UNAVAILABLE`. Ordinary live feeds are never substituted for OTC instruments.
- **Financial Precision**: All monetary and price columns use `DECIMAL` (`Numeric`), never `FLOAT` or `DOUBLE`.
- **Token & Session Security**: Short-lived JWT access tokens are kept in memory on the client; rotating refresh tokens are stored as SHA-256 hashes in MySQL and delivered via `HttpOnly` cookies. Password reset and email verification tokens are single-use and hashed at rest.

## Technology Stack

- **Frontend**: React 18, Vite, TypeScript, Tailwind CSS, React Router, Zustand, TanStack Query, Axios, TradingView Lightweight Charts, Lucide React
- **Backend**: Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy 2.x, Alembic, PyMySQL, Redis, WebSockets
- **Infrastructure**: MySQL 8+ (InnoDB), Redis 7+, Docker & Docker Compose
- **Testing**: Pytest, Vitest, React Testing Library, Playwright

## Environment Setup

Copy the example environment files and replace placeholder values before running in non-local environments:

```bash
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

Never commit `.env` files, API keys, database passwords, or JWT secrets.

## Running with Docker Compose

Start the full stack (MySQL, Redis, FastAPI backend, React frontend):

```bash
docker compose up --build -d
```

Apply database migrations and seed the initial multi-market catalog:

```bash
docker compose exec backend alembic upgrade head
docker compose exec backend python -m scripts.seed_foundation
```

Access the services:
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **Swagger Docs**: http://localhost:8000/docs

Shut down cleanly:

```bash
docker compose down
```

## Local Development Setup

### Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
python -m scripts.seed_foundation
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

## Database Migrations

Create a new migration after modifying SQLAlchemy models:

```bash
cd backend
alembic revision --autogenerate -m "describe_change"
alembic upgrade head
```

## Running Automated Tests

### Backend (Pytest)

```bash
cd backend
pytest -v
```

### Frontend (Vitest + React Testing Library)

```bash
cd frontend
npm test
```

### End-to-End (Playwright)

```bash
cd frontend
npm run test:e2e
```
