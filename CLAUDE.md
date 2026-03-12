# CLAUDE.md — DataForge AI

## Project Overview

DataForge AI is a full-stack SaaS platform for AI-powered data engineering pipeline generation. Users describe pipelines in natural language; an AI agent generates production-ready PySpark notebooks, Unity Catalog schemas, dashboards, data quality rules, and documentation — all optimized for Databricks.

## Tech Stack

- **Frontend**: Next.js 14 (App Router), TypeScript, Tailwind CSS, Zustand, Monaco Editor, React Flow, Recharts
- **Backend**: FastAPI (Python 3.11+), async SQLAlchemy, Alembic, Anthropic Claude API
- **Database**: PostgreSQL 16 (async via asyncpg)
- **Cache/Queue**: Redis 7, Celery
- **Infrastructure**: Docker Compose, Nginx

## Repository Structure

```
backend/           → FastAPI backend
  app/main.py      → App entry point, CORS, router registration
  app/config.py    → pydantic-settings (env-based config)
  app/database.py  → Async SQLAlchemy engine + session
  app/models/      → ORM: User, Project, Pipeline, Artifact
  app/schemas/     → Pydantic request/response models
  app/routers/     → API endpoints (health, projects, pipelines, artifacts)
  app/services/    → AI agent orchestration (agent_service.py is the core)
  app/prompts/     → LLM prompt templates (system, notebook, schema, dashboard, dq)
  app/utils/       → SSE event formatting, ZIP file creation
  alembic/         → Database migrations
  scripts/         → seed_demo_data.py
  tests/           → pytest tests

frontend/          → Next.js frontend
  app/             → App Router pages
  app/page.tsx     → Landing page
  app/(dashboard)/ → Dashboard layout with sidebar
  components/      → React components
  hooks/           → useSSE (streaming), usePipeline (queries)
  lib/             → API client (axios), Zustand store, utils
```

## Build & Run Commands

```bash
# Full stack (Docker)
docker compose up --build

# Backend only
cd backend && pip install -r requirements.txt && uvicorn app.main:app --reload

# Frontend only
cd frontend && npm install && npm run dev

# Run backend tests
cd backend && pytest tests/ -v

# Seed demo data
docker compose exec backend python -m scripts.seed_demo_data

# Lint backend
cd backend && black . && ruff check .

# Lint frontend
cd frontend && npm run lint
```

## Key Architecture Decisions

### AI Agent Pipeline (backend/app/services/agent_service.py)
The core generation flow is sequential with SSE streaming:
1. **Intent Parser** → Extracts structured JSON config from natural language
2. **Notebook Generator** → Full PySpark notebook with 9 sections
3. **Schema Generator** → Unity Catalog DDL + YAML metadata
4. **Dashboard Generator** → Recharts-compatible JSON with sample data
5. **DQ Rules Generator** → Great Expectations validation suite
6. **README Generator** → Comprehensive documentation

Each step streams token-by-token via SSE. Artifacts are extracted from `<artifact>` XML tags in the LLM response.

### Database
- 4 tables: `users`, `projects`, `pipelines`, `artifacts`
- Async SQLAlchemy with asyncpg driver
- Alembic for migrations (uses sync connection for migrations)
- Pipeline stores `conversation_history` (JSONB) for multi-turn refinement
- Artifacts store full file content as TEXT

### Frontend State
- **Zustand** for generation state (streaming events, current step)
- **TanStack Query v5** for server state (projects, pipelines, artifacts)
- **SSE** via custom `useSSE` hook supporting both GET (EventSource) and POST (fetch streaming)

### API Design
- All endpoints under `/api/v1/`
- Generation endpoints return `StreamingResponse` with `text/event-stream`
- Development mode uses a fixed demo user (UUID `00000000-...01`)
- Auth placeholder ready for Clerk integration

## Code Conventions

### Python (Backend)
- Use `async/await` for all database operations and API handlers
- Type hints on all function signatures
- Pydantic models for all request/response schemas
- Use `model_config = {"from_attributes": True}` for ORM → Pydantic

### TypeScript (Frontend)
- Functional components with hooks
- `"use client"` directive for interactive components
- Dynamic imports for heavy components (Monaco Editor)
- Path aliases: `@/` maps to project root

### PySpark Code Generation
- Always `from pyspark.sql import functions as F`
- Always `from pyspark.sql import types as T`
- Never `import *`
- Unity Catalog 3-part naming: `catalog.schema.table`
- `dbutils.widgets` for all parameters
- `# COMMAND ----------` cell separators
- Delta Lake with `.option("mergeSchema", "true")`

## Environment Variables

See `.env.example` for all required variables. Critical ones:
- `ANTHROPIC_API_KEY` — Required for AI generation
- `DATABASE_URL` — PostgreSQL connection (async: `postgresql+asyncpg://`)
- `REDIS_URL` — Redis connection for Celery

## Testing

Backend tests use `pytest` + `pytest-asyncio` + `httpx.AsyncClient` with `ASGITransport`.

```bash
cd backend && pytest tests/ -v
```

## Common Tasks

### Add a new API endpoint
1. Define Pydantic schema in `backend/app/schemas/`
2. Create route handler in `backend/app/routers/`
3. Register router in `backend/app/main.py`

### Add a new generation step
1. Add prompt template in `backend/app/prompts/`
2. Add step config to `GENERATION_STEPS` in `backend/app/services/agent_service.py`
3. Add artifact type to `ARTIFACT_TYPE_MAP`
4. Add tab in `frontend/components/pipeline/ArtifactTabs.tsx`

### Add a new frontend page
1. Create page file in `frontend/app/(dashboard)/`
2. Add nav link in `frontend/components/layout/Sidebar.tsx`
