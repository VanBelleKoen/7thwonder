# Seven Wonders Analytics 🏛️

A lightweight web app to **enter, track, and analyze Seven Wonders games** with zero spreadsheet pain. Designed for fast data entry during game night and clear insights afterward.

Built with **FastAPI**, **SQLite**, and **Plotly**, this project turns your game history into meaningful stats and visuals—without getting in the way of playing.

---

## Why this project?

If you regularly play Seven Wonders, you probably want answers to questions like:

* Who actually wins the most?
* Which categories matter most for each player?
* Who is consistent, and who spikes occasionally?

This app focuses on:

* **Fast, error-free data entry** during or right after a game
* **Clear analytics** that answer real questions
* **Local-first storage** (your data stays yours)

---

## Key Features

### 📊 Analytics Dashboard

* Overall game summary

  * Average score
  * Highest and lowest scores
  * Total games played
* Per-player aggregates

  * Average score
  * Win rate
  * High / low scores
* Category insights (Military, Money, Wonder, Culture, Trade, Guilds, Science)

  * Highest single-game scorer
  * Two most consistent performers per category
* Recent games overview (last 5 games)

### 📈 Visual Insights

* Interactive Plotly charts
* Score distribution over recent games
* Per-player extremes (high / low / average)

### ✍️ Easy Game Entry

* Create a new game in seconds
* Dropdown player selection with inline creation
* Dynamic rows and validation
* Automatic total score calculation

### 🔌 API-First Design

All analytics are available via REST endpoints:

* `GET /api/analytics/summary`
* `GET /api/analytics/players`
* `GET /api/analytics/recent-games`

This makes the app easy to extend or integrate with other tools.

---

## Tech Stack

* **Backend**: FastAPI
* **Database**: SQLite (file-backed, persistent)
* **Migrations**: Alembic
* **Charts**: Plotly
* **Testing**: Pytest
* **Tooling**: Make, Ruff, Black

---

## Quick Start

```bash
python -m venv .venv
source .venv/bin/activate
make install
cp .env.example .env
make migrate
make dev
```

Open:

* Dashboard: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
* New game: [http://127.0.0.1:8000/games/new](http://127.0.0.1:8000/games/new)

Optional sample data:

```bash
make seed
```

---

## Usage Flow

1. Start a new game
2. Select or create players
3. Enter category scores:

   * Military
   * Money
   * Wonder
   * Culture
   * Trade
   * Guilds
   * Science
4. Submit the game
5. Instantly review updated analytics

---

## Database & Persistence

By default, data is stored in:

```
data/sevenwonders.db
```

To change the location, update `DATABASE_URL` in `.env`:

```
sqlite:////Users/<you>/SevenWonders/db.sqlite3
```

This makes it easy to:

* Keep a long-term archive of games
* Sync data via Dropbox/iCloud
* Back up your full game history

---

## Make Commands

| Command         | Description                |
| --------------- | -------------------------- |
| `make install`  | Install dependencies       |
| `make migrate`  | Apply database migrations  |
| `make seed`     | Load sample data           |
| `make reset-db` | Reset database (dev only)  |
| `make dev`      | Run server with autoreload |
| `make test`     | Run test suite             |
| `make lint`     | Run Ruff linting           |
| `make format`   | Run Black formatting       |

---

## What this project is (and isn’t)

✅ A practical analytics tool for real Seven Wonders players
✅ Simple, local, and extensible
❌ Not a replacement for the game
❌ Not a heavy SaaS or cloud-dependent app

---

## Roadmap Ideas

* Expansion support (Leaders, Cities, Armada)
* Player comparison views
* Export to CSV / JSON
* Multiplayer live entry

---

## License

MIT — use it, fork it, extend it, and make game night better 🎲
