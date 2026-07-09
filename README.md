# High-Concurrency Ticket System

A portfolio FastAPI backend demonstrating concurrency-safe ticket booking with PostgreSQL row-level locking.

## Stack
- **Python 3.13** / **FastAPI** — async API framework
- **SQLAlchemy 2 async ORM** — database access layer
- **PostgreSQL 16** — primary datastore
- **asyncpg** — async Postgres driver
- **Alembic** — schema migrations
- **Docker / Compose** — containerised local environment

## Architecture highlights
- Seat holds expire after 10 minutes and are validated at checkout
- `SELECT … FOR UPDATE SKIP LOCKED` prevents double-booking under concurrent load
- Async engine and session throughout — no blocking I/O on the event loop

## Running with Docker (recommended)

```bash
docker compose up --build
```

The API is available at **http://localhost:8000**  
Interactive docs (Swagger UI): **http://localhost:8000/docs**

## Running locally

```bash
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
# set DATABASE_URL to a running Postgres instance, then:
uvicorn app.main:app --reload
```

## API overview

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | DB connectivity check |
| POST | `/users` | Create a user |
| POST | `/events` | Create an event |
| POST | `/events/{id}/seats` | Add a seat to an event |
| GET | `/events/{id}/seats` | List seats for an event |
| POST | `/locking/select-seat` | Lock a seat (`SKIP LOCKED`) |
| POST | `/holds` | Place a 10-minute hold |
| POST | `/checkout` | Confirm hold → booking + ticket |

## Running tests

```bash
pip install pytest pytest-asyncio aiosqlite httpx
pytest
```
