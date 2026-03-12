# DataForge AI

AI-powered data engineering pipeline builder for Databricks. Describe your pipeline in plain English — get production-ready PySpark notebooks, Unity Catalog schemas, dashboards, data quality rules, and documentation.

## Features

- **PySpark Notebooks**: Production-ready Databricks notebooks with proper `F.`/`T.` imports, widgets, Delta Lake patterns
- **Unity Catalog Schemas**: DDL statements and YAML metadata with 3-part naming
- **Dashboard Configs**: Recharts-compatible JSON with sample data for live previews
- **Data Quality Rules**: Great Expectations validation suites
- **Pipeline DAG**: Interactive React Flow diagrams showing data flow
- **Documentation**: Comprehensive README with architecture diagrams and runbooks
- **Real-time Streaming**: SSE-powered token-by-token generation output
- **Multi-turn Refinement**: Iterate on generated pipelines with follow-up instructions

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 14 (App Router), Tailwind CSS, Zustand, Monaco Editor, React Flow, Recharts |
| Backend | FastAPI, Python 3.11+, SQLAlchemy (async), Alembic |
| AI | Anthropic Claude API (claude-sonnet-4-20250514) with SSE streaming |
| Database | PostgreSQL 16 |
| Cache/Queue | Redis 7, Celery |
| Infra | Docker Compose, Nginx |

## Quick Start

### Prerequisites
- Docker and Docker Compose
- Anthropic API key

### Setup

```bash
# Clone the repo
git clone <repo-url>
cd dataforge-ai

# Copy environment file
cp .env.example .env

# Add your Anthropic API key to .env
# ANTHROPIC_API_KEY=sk-ant-...

# Start all services
docker compose up --build

# In a separate terminal, seed demo data
docker compose exec backend python -m scripts.seed_demo_data
```

### Access

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/api/docs

## Project Structure

```
dataforge-ai/
├── docker-compose.yml          # Full local dev stack
├── .env.example                # Environment template
├── nginx/nginx.conf            # Reverse proxy config
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── alembic/                # DB migrations
│   ├── app/
│   │   ├── main.py             # FastAPI entry point
│   │   ├── config.py           # pydantic-settings config
│   │   ├── database.py         # Async SQLAlchemy
│   │   ├── celery_app.py       # Celery config
│   │   ├── models/             # SQLAlchemy ORM (User, Project, Pipeline, Artifact)
│   │   ├── schemas/            # Pydantic request/response
│   │   ├── routers/            # API endpoints
│   │   ├── services/           # AI agent orchestration
│   │   ├── prompts/            # LLM prompt templates
│   │   └── utils/              # SSE helpers, file utils
│   ├── scripts/seed_demo_data.py
│   └── tests/
└── frontend/
    ├── Dockerfile
    ├── package.json
    ├── app/                    # Next.js App Router pages
    │   ├── page.tsx            # Landing page
    │   └── (dashboard)/        # Authenticated layout
    │       ├── projects/       # Project management
    │       └── pipeline/       # Pipeline builder & detail
    ├── components/
    │   ├── layout/             # Sidebar, Header, AppShell
    │   ├── pipeline/           # PipelineBuilder, AgentStream, DAGViewer, ArtifactTabs
    │   ├── editor/             # CodeViewer (Monaco), DiffViewer
    │   └── dashboard/          # DashboardPreview (Recharts)
    ├── hooks/                  # useSSE, usePipeline
    └── lib/                    # API client, Zustand store, utils
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/v1/health` | Health check |
| GET/POST | `/api/v1/projects` | List/create projects |
| GET/DELETE | `/api/v1/projects/{id}` | Get/delete project |
| GET/POST | `/api/v1/pipelines` | List/create pipelines |
| GET/DELETE | `/api/v1/pipelines/{id}` | Get/delete pipeline |
| POST | `/api/v1/pipelines/{id}/generate` | Trigger generation (SSE) |
| GET | `/api/v1/pipelines/{id}/stream` | Stream generation progress |
| POST | `/api/v1/pipelines/{id}/refine` | Refine with follow-up |
| GET | `/api/v1/pipelines/{id}/artifacts` | List artifacts |
| GET | `/api/v1/artifacts/{id}/download` | Download single file |
| POST | `/api/v1/pipelines/{id}/artifacts/download-all` | Download ZIP |

## Development

```bash
# Backend only
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload

# Frontend only
cd frontend
npm install
npm run dev

# Run backend tests
cd backend
pytest tests/ -v
```

## Architecture

```
User Input (NL) → Intent Parser → Pipeline Config (JSON)
                                        ↓
                    ┌───────────────────────────────────────┐
                    │  Notebook → Schema → Dashboard → DQ  │
                    │         → README (all via Claude)     │
                    └───────────────────────────────────────┘
                                        ↓
                              SSE Stream → Frontend
                                        ↓
                    ┌───────────────────────────────────────┐
                    │  DAG | Code | Schema | Charts | Docs  │
                    └───────────────────────────────────────┘
```
