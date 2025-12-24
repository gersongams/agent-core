# AgentCore

Multi-tenant memory, orchestration, and execution infrastructure for LLM agents. Built with Python, FastAPI, and LangGraph for high-volume, low-latency workloads.

## Features

- **Agent Orchestration** - Define and run agents with deterministic, replayable execution graphs
- **Vector Memory** - PostgreSQL + pgvector for semantic search across documents
- **Multi-Tenancy** - Organization-based isolation with RBAC permissions
- **Background Processing** - Celery + Redis for async agent execution
- **Observability** - OpenTelemetry tracing, Prometheus metrics, structured logging

## Architecture

```
apps/
  api/           # FastAPI application (routers, middleware, telemetry)
  worker/        # Celery workers (async agent execution)

core/
  agents/        # Agent logic (ReAct pattern, tools, state management)
  memory/        # Embeddings, retrieval, indexing
  auth/          # JWT authentication, password hashing
  llm/           # LLM provider abstraction (OpenAI, etc.)

db/
  models/        # SQLAlchemy models (User, Organization, Agent, Memory)
  migrations/    # Alembic database migrations

infra/
  compose.yaml   # Docker Compose (PostgreSQL, Redis, Prometheus, Grafana)
```

## Requirements

- Python 3.12+
- Docker and Docker Compose
- [uv](https://github.com/astral-sh/uv) (Python package manager)

## Quick Start

### 1. Clone and install dependencies

```bash
git clone <repo-url>
cd agent-core
uv sync
```

### 2. Start infrastructure services

```bash
docker compose -f infra/compose.yaml up -d
```

This starts:
- **PostgreSQL** (pgvector) on port 5441
- **Redis** on port 6381
- **Prometheus** on port 9090
- **Grafana** on port 3001 (admin/admin)

### 3. Run database migrations

```bash
uv run alembic upgrade head
```

### 4. Configure environment (optional)

Create a `.env` file in the project root:

```env
# Required for LLM features
OPENAI_API_KEY=sk-your-api-key

# Optional overrides
DATABASE_URL=postgresql://agentcore:agentcore@localhost:5441/agentcore
REDIS_URL=redis://localhost:6381/0
JWT_SECRET_KEY=your-production-secret-key
DEBUG=false
```

### 5. Start the API server

```bash
uv run uvicorn apps.api.main:app --reload
```

API available at: http://localhost:8000

### 6. Start the worker (for async agent execution)

```bash
uv run celery -A apps.worker.main worker -l info
```

## API Endpoints

### Health & Metrics
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| GET | `/metrics` | Prometheus metrics |

### Authentication
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/register` | Register user + organization |
| POST | `/auth/login` | Login, get access/refresh tokens |
| POST | `/auth/refresh` | Refresh access token |
| GET | `/auth/me` | Get current user info |

### Agents
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/agents` | Create agent |
| GET | `/agents` | List agents |
| GET | `/agents/{id}` | Get agent details |
| PUT | `/agents/{id}` | Update agent |
| DELETE | `/agents/{id}` | Delete agent |
| POST | `/agents/{id}/run` | Run agent (sync or async) |
| GET | `/agents/{id}/runs` | List agent runs |

### Memory
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/memory/documents` | Upload and index document |
| GET | `/memory/documents` | List documents |
| DELETE | `/memory/documents/{id}` | Delete document |
| POST | `/memory/search` | Vector similarity search |

## Development

### Run linter

```bash
uv run ruff check .
```

### Run tests

```bash
uv run pytest
```

### Create a database migration

```bash
uv run alembic revision --autogenerate -m "description of changes"
uv run alembic upgrade head
```

### Rollback migration

```bash
uv run alembic downgrade -1
```

## Technology Stack

| Component | Technology |
|-----------|------------|
| Runtime | Python 3.12 (async-first) |
| API | FastAPI + Pydantic |
| Database | PostgreSQL + pgvector |
| ORM | SQLAlchemy + Alembic |
| Background Jobs | Celery + Redis |
| LLM Framework | LangGraph / LangChain |
| Observability | OpenTelemetry, Prometheus, structlog |

## License

MIT
