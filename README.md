# ConstructIQ 🏗️

AI-powered construction project intelligence platform. Ingests construction drawing sets (PDF),
extracts sheet-level metadata and content, and lets project managers search and query their
documents in plain English.

## Modules (build status)

| # | Module | Status |
|---|--------|--------|
| 1 | Drawing Intelligence Engine | 🚧 In progress (Phase 1) |
| 2 | RFI & Submittal Autopilot | Planned |
| 3 | Schedule Risk Predictor | Planned |
| 4 | Cost Anomaly Detector | Planned |
| 5 | Bluebeam Integration Layer | Planned |

## Architecture

```
ConstructIQ/
├── backend/              # FastAPI application
│   ├── app/
│   │   ├── api/          # HTTP route handlers (thin)
│   │   ├── services/     # Business logic: PDF ingestion, search, AI
│   │   │   └── ai/       # Pluggable AI provider (mock | claude)
│   │   ├── models/       # SQLAlchemy ORM models
│   │   └── schemas/      # Pydantic request/response schemas
│   └── tests/
├── frontend/             # React + TypeScript (Vite)
├── sample_data/          # Generated demo drawing sets
└── scripts/              # Dev utilities (sample PDF generator, etc.)
```

**Design choices**

- **Database:** SQLite by default (zero setup), PostgreSQL via `DATABASE_URL` env var.
  All access goes through SQLAlchemy so the swap is config-only.
- **Search:** SQLite FTS5 full-text index over extracted sheet text. Upgrade path: Postgres
  `tsvector`, then vector search (FAISS) when embeddings land.
- **AI:** `AIProvider` interface. `MockProvider` runs with no API keys; `ClaudeProvider`
  activates automatically when `ANTHROPIC_API_KEY` is set.

## Quick start

```bash
# Backend
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload                        # http://localhost:8000/docs

# Frontend
cd frontend
npm install
npm run dev                                          # http://localhost:5173

# Generate + ingest a demo drawing set
python scripts/generate_sample_pdf.py
```

## Configuration

Copy `backend/.env.example` to `backend/.env`:

| Variable | Default | Purpose |
|----------|---------|---------|
| `DATABASE_URL` | `sqlite:///./constructiq.db` | Any SQLAlchemy URL (Postgres supported) |
| `ANTHROPIC_API_KEY` | _(unset → mock AI)_ | Enables real Claude-powered Q&A |
| `STORAGE_DIR` | `./storage` | Where uploaded PDFs are kept |
