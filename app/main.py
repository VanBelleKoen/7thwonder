import logging
from pathlib import Path
from typing import Dict, List, Optional, cast

from fastapi import Depends, FastAPI, Request, status
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import func
from sqlalchemy.orm import Session

from . import __version__
from .config import settings
from .db.models import Player
from .db.session import get_session
from .schemas import (
    GameEntryPayload,
    PlayerAggregateResponse,
    RecentGame,
    RecentGamePlayer,
    ScoreSummaryResponse,
    WonderAggregateResponse,
)
from .services.analytics import (
    get_category_preferences,
    get_overall_summary,
    get_player_aggregates,
    get_recent_games,
    get_wonder_aggregates,
)
from .services.charts import render_player_extrema_bars, render_player_score_distributions
from .services.game_entry import record_game
from .schemas import PlayerScoreInput, ScoreBreakdownInput

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
PLOTS_DIR = STATIC_DIR / "plots"

SCORE_FIELDS = [
    "military",
    "money",
    "wonder",
    "culture",
    "trade",
    "guilds",
    "science",
]

DEFAULT_PLAYER_ROWS = 3
DASHBOARD_RECENT_GAMES_LIMIT = 5

logger = logging.getLogger(__name__)


class FormValidationError(Exception):
    def __init__(self, message: str, rows: List[Dict[str, int | str]], notes: str):
        super().__init__(message)
        self.rows = rows
        self.notes = notes

app = FastAPI(title=settings.app_name, version=__version__)

# Ensure templates and static directories exist during runtime.
TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)
PLOTS_DIR.mkdir(parents=True, exist_ok=True)

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _load_plot_html(path: Optional[Path]) -> Optional[str]:
    if path is None:
        return None
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def _empty_player_rows(count: int = DEFAULT_PLAYER_ROWS) -> List[Dict[str, int | str]]:
    rows: List[Dict[str, int | str]] = []
    for _ in range(count):
        row: Dict[str, int | str] = {"name": "", "wonder_board": ""}
        for field in SCORE_FIELDS:
            row[field] = ""
        rows.append(row)
    return rows


def _pad_rows(rows: List[Dict[str, int | str]], minimum: int = DEFAULT_PLAYER_ROWS) -> List[Dict[str, int | str]]:
    padded = list(rows)
    while len(padded) < minimum:
        padded.append({"name": "", "wonder_board": "", **{field: "" for field in SCORE_FIELDS}})
    return padded


def _get_player_choices(session: Session) -> List[str]:
    rows = session.query(Player.name).order_by(Player.name.asc()).all()
    return [name for (name,) in rows]


async def _parse_game_form(request: Request) -> Dict[str, object]:
    form = await request.form()
    names = form.getlist("player_name")
    wonder_boards = form.getlist("wonder_board")
    notes = form.get("notes") or None

    score_columns = {field: form.getlist(field) for field in SCORE_FIELDS}

    players_inputs: List[PlayerScoreInput] = []
    preserved_rows: List[Dict[str, int | str]] = []

    for index, name in enumerate(names):
        if not name and all((score_columns[field][index] if index < len(score_columns[field]) else "") == "" for field in SCORE_FIELDS):
            continue

        scores_dict: Dict[str, int] = {}
        wonder_board = wonder_boards[index].strip() if index < len(wonder_boards) and wonder_boards[index] else ""
        preserved_row: Dict[str, int | str] = {"name": name, "wonder_board": wonder_board}
        for field in SCORE_FIELDS:
            values = score_columns[field]
            value_str = values[index] if index < len(values) else "0"
            preserved_row[field] = value_str
            try:
                value_int = int(value_str or 0)
            except ValueError as exc:
                raise FormValidationError(
                    f"Invalid score value for {field}.",
                    _pad_rows(preserved_rows + [preserved_row]),
                    notes or "",
                ) from exc
            scores_dict[field] = value_int
        preserved_rows.append(preserved_row)

        players_inputs.append(
            PlayerScoreInput(
                name=name,
                wonder_board=wonder_board or None,
                scores=ScoreBreakdownInput(**scores_dict),
            )
        )

    payload = GameEntryPayload(played_at=None, notes=notes, players=players_inputs)

    return {
        "payload": payload,
        "preserved_rows": _pad_rows(preserved_rows or _empty_player_rows(len(names) or DEFAULT_PLAYER_ROWS)),
        "notes": notes or "",
    }


def _recent_games_for_template(recent_games: List[dict]) -> List[dict]:
    return recent_games[:DASHBOARD_RECENT_GAMES_LIMIT]


@app.get("/health", tags=["meta"])
async def health_check() -> JSONResponse:
    """Expose a simple health-check endpoint for monitoring."""
    return JSONResponse(content={"status": "ok"})

@app.get("/", include_in_schema=False)
async def index(request: Request, session: Session = Depends(get_session)):
    """Render the home dashboard with analytics summaries and charts."""

    summary = get_overall_summary(session)
    aggregates = get_player_aggregates(session)
    wonder_aggregates = get_wonder_aggregates(session)
    category_preferences = get_category_preferences(session)
    recent_games = get_recent_games(session, limit=DASHBOARD_RECENT_GAMES_LIMIT)
    all_games = get_recent_games(session, limit=10000)

    extremes_path = render_player_extrema_bars(aggregates, output_dir=PLOTS_DIR)
    distribution_path = render_player_score_distributions(all_games, output_dir=PLOTS_DIR)

    context: Dict[str, object] = {
        "page_title": settings.app_name,
        "summary": summary,
        "aggregates": aggregates,
        "wonder_aggregates": wonder_aggregates,
        "category_preferences": category_preferences,
        "recent_games": _recent_games_for_template(recent_games),
        "charts": {
            "extremes": _load_plot_html(extremes_path),
            "distribution": _load_plot_html(distribution_path),
        },
        "new_game": request.query_params.get("new_game") == "1",
        "error": None,
        "success": "Game recorded successfully." if request.query_params.get("new_game") == "1" else None,
    }

    return templates.TemplateResponse(request=request, name="index.html", context=context)


@app.get("/games/new", include_in_schema=False)
async def new_game_form(request: Request, session: Session = Depends(get_session)):
    """Render the form for recording a new game."""

    player_choices = _get_player_choices(session)

    player_added = request.query_params.get("player_added")
    player_error_code = request.query_params.get("player_error")

    player_success: Optional[str] = None
    player_error: Optional[str] = None

    if player_added:
        player_success = f'Player "{player_added}" created.'

    if player_error_code == "empty":
        player_error = "Player name is required."
    elif player_error_code == "duplicate":
        player_error = "Player already exists."
    elif player_error_code:
        player_error = "Unable to create player. Please try again."

    context: Dict[str, object] = {
        "page_title": "Record Game",
        "player_rows": _empty_player_rows(),
        "score_fields": SCORE_FIELDS,
        "error": None,
        "success": None,
        "notes_value": "",
        "player_choices": player_choices,
        "player_success": player_success,
        "player_error": player_error,
    }
    return templates.TemplateResponse(request=request, name="game_form.html", context=context)


@app.post("/games/new", include_in_schema=False)
async def submit_game(request: Request, session: Session = Depends(get_session)):
    """Handle submission of a new Seven Wonders game."""

    player_choices = _get_player_choices(session)

    payload: GameEntryPayload | None = None
    preserved_rows: List[Dict[str, int | str]] = _empty_player_rows()
    notes_value = ""

    try:
        parsed = await _parse_game_form(request)
        parsed_payload = parsed.get("payload")
        parsed_rows = parsed.get("preserved_rows")
        parsed_notes = parsed.get("notes")

        if not isinstance(parsed_payload, GameEntryPayload):
            raise TypeError("parsed payload missing")
        if not isinstance(parsed_rows, list) or not all(isinstance(row, dict) for row in parsed_rows):
            raise TypeError("parsed rows missing")
        payload = parsed_payload
        preserved_rows = cast(List[Dict[str, int | str]], parsed_rows)
        notes_value = str(parsed_notes or "")
    except FormValidationError as exc:
        context: Dict[str, object] = {
            "page_title": "Record Game",
            "player_rows": exc.rows,
            "score_fields": SCORE_FIELDS,
            "error": str(exc),
            "success": None,
            "notes_value": exc.notes,
            "player_choices": player_choices,
            "player_success": None,
            "player_error": None,
        }
        return templates.TemplateResponse(request=request, name="game_form.html", context=context, status_code=status.HTTP_400_BAD_REQUEST)
    except Exception as exc:  # pragma: no cover - guard for unforeseen issues
        logger.exception("Unexpected error during game submission", exc_info=exc)
        context: Dict[str, object] = {
            "page_title": "Record Game",
            "player_rows": preserved_rows if "preserved_rows" in locals() else _empty_player_rows(),
            "score_fields": SCORE_FIELDS,
            "error": "Unexpected error while processing the form.",
            "success": None,
            "notes_value": notes_value if "notes_value" in locals() else "",
            "player_choices": player_choices,
            "player_success": None,
            "player_error": None,
        }
        return templates.TemplateResponse(request=request, name="game_form.html", context=context, status_code=status.HTTP_500_INTERNAL_SERVER_ERROR)

    assert payload is not None  # mypy/type narrowing safeguard

    try:
        record_game(session, payload)
    except ValueError as exc:
        context: Dict[str, object] = {
            "page_title": "Record Game",
            "player_rows": preserved_rows,
            "score_fields": SCORE_FIELDS,
            "error": str(exc),
            "success": None,
            "notes_value": notes_value,
            "player_choices": player_choices,
            "player_success": None,
            "player_error": None,
        }
        return templates.TemplateResponse(request=request, name="game_form.html", context=context, status_code=status.HTTP_400_BAD_REQUEST)

    redirect_url = request.url_for("index").include_query_params(new_game="1")
    return RedirectResponse(str(redirect_url), status_code=status.HTTP_303_SEE_OTHER)


@app.post("/players", include_in_schema=False)
async def create_player(request: Request, session: Session = Depends(get_session)):
    form = await request.form()
    raw_name = form.get("new_player_name") or ""
    name = raw_name.strip()

    if not name:
        redirect_url = request.url_for("new_game_form").include_query_params(player_error="empty")
        return RedirectResponse(str(redirect_url), status_code=status.HTTP_303_SEE_OTHER)

    existing = (
        session.query(Player)
        .filter(func.lower(Player.name) == name.lower())
        .one_or_none()
    )
    if existing is not None:
        redirect_url = request.url_for("new_game_form").include_query_params(player_error="duplicate")
        return RedirectResponse(str(redirect_url), status_code=status.HTTP_303_SEE_OTHER)

    player = Player(name=name)
    session.add(player)
    session.flush()

    redirect_url = request.url_for("new_game_form").include_query_params(player_added=name)
    return RedirectResponse(str(redirect_url), status_code=status.HTTP_303_SEE_OTHER)


@app.get("/api/analytics/summary", response_model=ScoreSummaryResponse, tags=["analytics"])
def api_summary(session: Session = Depends(get_session)) -> ScoreSummaryResponse:
    summary = get_overall_summary(session)
    return ScoreSummaryResponse.from_dataclass(summary)


@app.get("/api/analytics/players", response_model=List[PlayerAggregateResponse], tags=["analytics"])
def api_player_aggregates(session: Session = Depends(get_session)) -> List[PlayerAggregateResponse]:
    aggregates = get_player_aggregates(session)
    return [PlayerAggregateResponse.from_dataclass(item) for item in aggregates]


@app.get("/api/analytics/wonders", response_model=List[WonderAggregateResponse], tags=["analytics"])
def api_wonder_aggregates(session: Session = Depends(get_session)) -> List[WonderAggregateResponse]:
    aggregates = get_wonder_aggregates(session)
    return [WonderAggregateResponse.from_dataclass(item) for item in aggregates]


@app.get("/api/analytics/recent-games", response_model=List[RecentGame], tags=["analytics"])
def api_recent_games(limit: int = 10, session: Session = Depends(get_session)) -> List[RecentGame]:
    games = get_recent_games(session, limit=limit)
    return [
        RecentGame(
            id=game["id"],
            played_at=game["played_at"],
            notes=game.get("notes"),
            players=[RecentGamePlayer(**player) for player in game.get("players", [])],
        )
        for game in games
    ]
