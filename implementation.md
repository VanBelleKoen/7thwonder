# Implementation Plan

This plan targets a lightweight web application that supports structured data entry for Seven Wonders board game sessions and exposes statistical summaries plus charts. Steps are ordered so an autonomous agent can execute them sequentially.

## 1. Project Setup

1. Create a new Git repository (if not already present) and initialize a Python 3.11+ virtual environment.
2. Add base tooling dependencies: `fastapi`, `uvicorn[standard]`, `sqlalchemy`, `alembic`, `pydantic`, `jinja2`, `python-multipart`, `pandas`, `matplotlib`, and `plotly`.
3. Configure project layout:
   - `app/__init__.py`
   - `app/main.py`
   - `app/config.py`
   - `app/db/__init__.py`
   - `app/db/models.py`
   - `app/db/session.py`
   - `app/db/migrations/`
   - `app/schemas.py`
   - `app/services/analytics.py`
   - `app/services/charts.py`
   - `app/services/game_entry.py`
   - `app/templates/`
   - `app/static/`
4. Set up a basic FastAPI application skeleton in `app/main.py` with a health-check endpoint.
5. Add starter Jinja2 template configuration for rendering HTML responses (FastAPI + `jinja2`).
6. Configure linting/formatting (e.g., `ruff`, `black`) and add `pre-commit` hooks if desired.

### Step 1 Progress (2025-12-15)

- ✅ Established the FastAPI skeleton (`app/main.py`) with health-check and template-backed index routes, plus static asset mounting.
- ✅ Added initial Jinja2 templates (`app/templates/base.html`, `app/templates/index.html`) and placeholder static assets (`app/static/css/main.css`, `app/static/js/main.js`).
- ✅ Created foundational package layout for config, database, services, scripts, and tests as outlined in this section.
- ✅ Captured required tooling dependencies inside `requirements.txt` and introduced a helper `Makefile` for install/dev/lint/format/test flows.
- ⏭️ Git repository initialization and virtual environment creation remain manual steps for the next engineer on the workstation.
- ⏭️ Pre-commit hook setup still pending; re-evaluate once linting preferences are finalized.

## 2. Configuration & Environment Management

1. In `app/config.py`, implement settings via Pydantic `BaseSettings` with overrides from environment variables (`DATABASE_URL`, `APP_ENV`, etc.).
2. Create `.env.example` with default values, including SQLite connection string (e.g., `sqlite:///./data/sevenwonders.db`).
3. Ensure the application loads configuration on startup and makes it available to other modules.

### Step 2 Progress (2025-12-15)

- ✅ Added settings loader in `app/config.py` using `pydantic-settings`, backed by cached accessors and default SQLite location under `data/`.
- ✅ Generated `.env.example` documenting expected environment variables and ensuring downstream environments can bootstrap quickly.
- ✅ Wired FastAPI instantiation and database session factory to consume central settings; database directory now created automatically when settings load.
- ⏭️ Consider enriching settings with optional analytics/chart toggles when those features land.

## 3. Database Design & Initialization

### 3.1 Schema Definition

Define the following SQLAlchemy models in `app/db/models.py`:

- `Player`: `id`, `name` (unique), `created_at`.
- `Game`: `id`, `played_at`, `notes` (optional free text).
- `GamePlayer`: associative table linking `Game` and `Player`, containing per-player totals and ranking.
- `ScoreBreakdown`: child table of `GamePlayer` capturing per-category points: `military`, `money`, `wonder`, `culture`, `trade`, `guilds`, `science`, `total` (computed or stored), with automatic validation to ensure `total` equals the sum of categories.

### Step 3.1 Progress (2025-12-15)

- ✅ Implemented ORM models in `app/db/models.py` with relationships linking games, players, and per-player entries.
- ✅ Added category breakdown model enforcing total-score integrity via SQLAlchemy events.
- ⏭️ Need to revisit score validation once service layer introduces richer business rules (e.g., computed totals flowing back to `GamePlayer.total_score`).

### 3.2 Migration Strategy

1. Configure Alembic in `app/db/migrations` with `env.py` pointing to SQLAlchemy models metadata.
2. Generate an initial migration script (`alembic revision --autogenerate -m "create base tables"`).
3. Apply migrations (`alembic upgrade head`) during setup.
4. Document that running `alembic upgrade head` synchronizes schema for new environments.

### Step 3.2 Progress (2025-12-15)

- ✅ Added Alembic scaffolding (`alembic.ini`, `app/db/migrations/env.py`, template, versions folder) wired to runtime settings metadata.
- ✅ Authored initial migration `20251215_000001_create_base_tables.py` establishing players, games, associations, and score breakdown tables.
- ⏭️ Pending manual execution of `alembic upgrade head` in local environments; note to verify migration against fresh databases.

### 3.3 Database Operations

1. Implement `SessionLocal` and engine factory in `app/db/session.py` with scoped sessions.
2. Add helper utilities to create or reset the SQLite database file if missing.
3. Provide seed script (optional) for sample players/games in `scripts/seed_data.py`.

### Step 3.3 Progress (2025-12-15)

- ✅ Expanded `app/db/session.py` with reusable engine factory, transactional context manager, FastAPI dependency helper, and schema reset utilities.
- ✅ Seed script now creates sample players/game data through ORM models (`scripts/seed_data.py`).
- ✅ Database helpers implicitly ensure SQLite directories exist via configuration module.
- ⏭️ Consider adding CLI entry point or Makefile task for running the seed/reset helpers once workflows stabilize.

## 4. Service Layer

### 4.1 Data Entry Workflow (`app/services/game_entry.py`)

1. Implement functions to:
   - Create new `Game` with timestamp.
   - Upsert players by name.
   - Validate incoming score payloads (per-player category scores).
   - Persist `GamePlayer` rows with computed totals and placements.
2. Include guard rails: ensure at least 3 players; enforce numeric score ranges; auto-calculate total scores.
3. Add unit tests covering the workflow (`tests/test_game_entry.py`).

### Step 4.1 Progress (2025-12-15)

- ✅ Added Pydantic schemas capturing player scores, validating counts/uniqueness, and exposing response structures.
- ✅ Implemented `record_game` workflow handling player upsert, game creation, total computation, and ranking with tie-awareness.
- ✅ Seeded regression test (`tests/test_game_entry.py`) exercising the persistence flow against an in-memory SQLite database.
- ⏭️ Future enhancements: extend guard rails for variant-specific rules and integrate with API endpoints once routing is established.

### 4.2 Analytics (`app/services/analytics.py`)

1. Build query helpers returning:
   - Overall winner history (counts, most frequent winner).
   - Average/highest/lowest scores overall and per player.
   - Recent games summary.
2. Use SQLAlchemy queries or Pandas for aggregations. Cache results for frequently accessed views if performance needs arise.
3. Expose typed response models via Pydantic schema definitions in `app/schemas.py`.

### Step 4.2 Progress (2025-12-15)

- ✅ Implemented analytics helpers (`get_overall_summary`, `get_player_aggregates`, `get_recent_games`) leveraging SQLAlchemy queries and dataclass representations.
- ✅ Added dataclass structures for aggregates and summaries, ready for serialization via upcoming API schemas.
- ⏭️ Still need to expose these results through FastAPI endpoints and consider caching once load patterns are known.

### 4.3 Charting (`app/services/charts.py`)

1. Implement functions that accept analytics dataframes and produce charts:
   - Average scores over time (line chart).
   - Highest/lowest scores (bar charts).
   - Per-player score distributions.
2. Generate Plotly figures saved as HTML fragments or static PNGs into `app/static/plots/`.
3. Provide utilities to refresh charts on demand or schedule regeneration after each new game entry.

### Step 4.3 Progress (2025-12-15)

- ✅ Created Plotly-based renderers generating HTML snippets for average score trends, player extremes, and score distributions (`app/services/charts.py`).
- ✅ Outputs default to `app/static/plots/` with option to override directories for testing/automation contexts.
- ⏭️ Pending integration hooks to regenerate charts after new game submissions and embed results into dashboard templates.

## 5. API & UI Layer

1. In `app/main.py`, assemble FastAPI routers:
   - `/` dashboard page (HTML) summarizing latest statistics and embedding charts.
   - `/games/new` form (GET/POST) for data entry with validation errors surfaced in the UI.
   - `/api/analytics/...` endpoints returning JSON for each calculated metric (usable for future integrations).
2. Implement form templates in `app/templates/` using Jinja2, providing fields for player names and per-category scores. Include dynamic JS to add additional players.
3. Add static assets (CSS, JS) in `app/static/` for layout and client-side enhancements.
4. Introduce templated partials for chart embedding (include Plotly JS loader once, embed figure divs per chart).

### Step 5 Progress (2025-12-15)

- ✅ Built dashboard, game-entry, and analytics API routes in `app/main.py`, including success/error messaging and dependency-managed database sessions.
- ✅ Added Jinja templates for the dashboard and game form with dynamic player rows, plus enhanced CSS/JS assets to support navigation and interactivity.
- ✅ Embedded Plotly chart fragments into the dashboard, regenerating visuals from analytics data on each request.
- ⏭️ Future enhancement: introduce background tasks or caching to avoid regenerating charts on every dashboard hit if performance becomes a concern.

## 6. Testing Strategy

1. Configure `pytest` with `pytest-asyncio` for FastAPI endpoint tests.
2. Add fixtures for temporary SQLite databases (in-memory) to isolate tests from production data.
3. Write coverage for:
   - Service layer validation logic.
   - Analytics calculations (edge cases: ties, minimal game counts).
   - API endpoints (form submission success/failure, JSON outputs).
4. Run tests via `pytest` command and ensure they pass before deployment.

### Step 6 Progress (2025-12-15)

- ✅ Introduced focused unit tests for game entry, analytics, chart generation, and new FastAPI routes/API endpoints using in-memory SQLite plus dependency overrides.
- ⏭️ Outstanding: broaden test coverage for edge-case analytics scenarios, async behaviours, and template rendering nuances as features evolve.

## 7. Local Development Workflow

1. Provide `Makefile` or `tasks.py` with shortcuts:
   - `make install` → install dependencies.
   - `make migrate` → run Alembic migrations.
   - `make dev` → `uvicorn app.main:app --reload`.
2. Document how to start the dev server: `uvicorn app.main:app --reload`.
3. Specify how to create the first admin (if needed for future features) or seed data.
4. Include instructions for running tests (`pytest`) and lint (`ruff check`).

### Step 7 Progress (2025-12-15)

- ✅ Expanded `Makefile` with `migrate`, `seed`, and `reset-db` helpers in addition to install/dev/lint/format/test commands.
- ✅ Documented make targets, quickstart instructions, and local database persistence guidance in `readme.md` to help new contributors get running quickly.

## 8. Deployment Considerations

Given the app will only run locally, focus on keeping the SQLite database persistent and providing guidance for relocating/backing up the file if desired.

### Step 8 Progress (2025-12-15)

- ✅ Documented SQLite persistence and relocation instructions in the README; `.env.example` now highlights how to point to alternate data paths.
- ✅ Removed container-specific artifacts to keep the repository focused on local execution.
- ⏭️ Consider scripting automated local backups if users request tooling around safeguarding the database file.

## 9. Operational Notes

- **Database Maintenance**: run `alembic upgrade head` on deploys; back up the SQLite file or Postgres DB regularly.
- **Data Integrity**: add constraints to prevent duplicate player names; enforce total equals breakdown sum via SQLAlchemy events or database triggers if needed.
- **Extensibility**: structure analytics services to allow adding new metrics without touching UI templates (e.g., register new cards in dashboard config).

## 10. Getting Started Summary

1. `python -m venv .venv && source .venv/bin/activate`
2. `pip install -r requirements.txt`
3. `alembic upgrade head`
4. `uvicorn app.main:app --reload`
5. Access the dashboard at `http://127.0.0.1:8000/`

Follow the numbered sections in order. Each completes prerequisites for the next, ensuring a working end-to-end application when executed diligently.
