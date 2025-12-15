from datetime import UTC, datetime

import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base
from app.schemas import GameEntryPayload, PlayerScoreInput, ScoreBreakdownInput
from app.services.analytics import get_overall_summary, get_player_aggregates, get_recent_games
from app.services.analytics import get_category_preferences
from app.services.game_entry import record_game


def _seed_game(session, players):
    payload = GameEntryPayload(
        played_at=datetime(2025, 12, 1, 19, 0, 0, tzinfo=UTC),
        notes="Test game",
        players=players,
    )
    record_game(session, payload)
    session.flush()


def _build_session():
    engine = create_engine(
        "sqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    return Session()


def test_get_overall_summary_and_player_aggregates():
    session = _build_session()

    _seed_game(
        session,
        [
            PlayerScoreInput(
                name="Alex",
                scores=ScoreBreakdownInput(military=3, money=4, wonder=5, culture=6, trade=2, guilds=1, science=4),
            ),
            PlayerScoreInput(
                name="Jamie",
                scores=ScoreBreakdownInput(military=6, money=3, wonder=4, culture=5, trade=3, guilds=2, science=5),
            ),
            PlayerScoreInput(
                name="Sam",
                scores=ScoreBreakdownInput(military=2, money=5, wonder=6, culture=4, trade=1, guilds=0, science=3),
            ),
        ],
    )

    _seed_game(
        session,
        [
            PlayerScoreInput(
                name="Alex",
                scores=ScoreBreakdownInput(military=2, money=3, wonder=4, culture=5, trade=1, guilds=0, science=2),
            ),
            PlayerScoreInput(
                name="Jamie",
                scores=ScoreBreakdownInput(military=8, money=4, wonder=3, culture=6, trade=2, guilds=1, science=4),
            ),
            PlayerScoreInput(
                name="Sam",
                scores=ScoreBreakdownInput(military=-1, money=2, wonder=5, culture=3, trade=1, guilds=1, science=3),
            ),
        ],
    )

    _seed_game(
        session,
        [
            PlayerScoreInput(
                name="Alex",
                scores=ScoreBreakdownInput(military=0, money=2, wonder=3, culture=4, trade=1, guilds=0, science=2),
            ),
            PlayerScoreInput(
                name="Jamie",
                scores=ScoreBreakdownInput(military=5, money=3, wonder=4, culture=5, trade=3, guilds=2, science=6),
            ),
            PlayerScoreInput(
                name="Sam",
                scores=ScoreBreakdownInput(military=4, money=1, wonder=2, culture=3, trade=2, guilds=1, science=3),
            ),
        ],
    )

    summary = get_overall_summary(session)
    assert summary.highest_score > 0
    assert summary.average_score > 0
    assert summary.games_count == 3
    assert summary.highest_player == "Jamie"
    assert summary.lowest_player == "Alex"

    aggregates = get_player_aggregates(session)
    assert len(aggregates) == 3
    assert aggregates[0].wins == 3
    assert aggregates[0].win_rate == 1.0

    recent_games = get_recent_games(session, limit=1)
    assert len(recent_games) == 1
    assert recent_games[0]["players"][0]["rank"] == 1

    category_preferences = get_category_preferences(session)
    assert category_preferences
    military_pref = next(item for item in category_preferences if item.category == "Military")
    assert military_pref.highest_score_player == "Jamie"
    assert military_pref.highest_score == 8
    assert military_pref.consistent_player == "Jamie"
    assert military_pref.consistent_average > 6.0
    assert military_pref.above_average_rate == pytest.approx(1.0)
    assert military_pref.secondary_consistent_player == "Sam"
    assert military_pref.secondary_consistent_average == pytest.approx(1.67, abs=0.01)
    assert military_pref.secondary_above_average_rate == pytest.approx(1 / 3, abs=0.01)
