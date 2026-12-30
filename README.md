# Sample Items API (`sw-factory-sample-app-items-py`)

A tiny in-memory FastAPI service and pure-Python service module (`items/service.py`) designed as a Python target repository for the [Software Factory ADK + Antigravity workshop](https://github.com/geshan/software-factory-agy-adk). No external database is required.

## Prerequisites

- [`uv`](https://docs.astral.sh/uv/) (with Python `>=3.11`)

## Setup

```bash
uv sync
```

## Run the API Server

Start the FastAPI server with `uvicorn` (port `8080` avoids colliding with `adk web` on port `8000`):

```bash
uv run uvicorn items.main:app --reload --port 8080
```

In Google Cloud Shell, use **Web Preview -> Change port -> 8080** to view the app or interactive docs.

- Health check: `http://localhost:8080/health`
- Interactive Swagger UI: `http://localhost:8080/docs`

## Try the Endpoints

```bash
# 1. Health check
curl http://localhost:8080/health

# 2. Create an item
curl -X POST http://localhost:8080/items \
  -H "Content-Type: application/json" \
  -d '{"title": "Write demo tests", "description": "Cover edge cases", "status": "todo"}'

# 3. List all items (filter by status: todo, in_progress, done, and/or search by title)
curl http://localhost:8080/items
curl "http://localhost:8080/items?status=todo"
curl "http://localhost:8080/items?title=demo"

# 4. Update an item
curl -X PATCH http://localhost:8080/items/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "in_progress"}'
```

## Run Tests

```bash
uv run pytest -v
```
