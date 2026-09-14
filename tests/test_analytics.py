from datetime import UTC, datetime

import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base
from app.schemas import GameEntryPayload, PlayerScoreInput, ScoreBreakdownInput
from app.services.analytics import get_overall_summary, get_player_aggregates, get_recent_games, get_wonder_aggregates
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


def test_player_aggregates_prioritize_win_rate_over_average_score():
    session = _build_session()

    for player_a_score, player_b_score in [(10, 5), (10, 5), (1, 30)]:
        _seed_game(
            session,
            [
                PlayerScoreInput(
                    name="A",
                    scores=ScoreBreakdownInput(
                        military=player_a_score,
                        money=0,
                        wonder=0,
                        culture=0,
                        trade=0,
                        guilds=0,
                        science=0,
                    ),
                ),
                PlayerScoreInput(
                    name="B",
                    scores=ScoreBreakdownInput(
                        military=player_b_score,
                        money=0,
                        wonder=0,
                        culture=0,
                        trade=0,
                        guilds=0,
                        science=0,
                    ),
                ),
                PlayerScoreInput(
                    name="C",
                    scores=ScoreBreakdownInput(
                        military=0,
                        money=0,
                        wonder=0,
                        culture=0,
                        trade=0,
                        guilds=0,
                        science=0,
                    ),
                ),
            ],
        )

    aggregates = get_player_aggregates(session)

    assert aggregates[0].name == "A"
    assert aggregates[0].win_rate == pytest.approx(2 / 3)
    assert aggregates[1].average_score > aggregates[0].average_score


def test_derived_metrics_include_margin_consistency_and_wonder_board():
    session = _build_session()
    _seed_game(
        session,
        [
            PlayerScoreInput(name="A", wonder_board="Alexandria", scores=ScoreBreakdownInput(military=10, money=0, wonder=0, culture=0, trade=0, guilds=0, science=0)),
            PlayerScoreInput(name="B", wonder_board="Giza", scores=ScoreBreakdownInput(military=5, money=0, wonder=0, culture=0, trade=0, guilds=0, science=0)),
            PlayerScoreInput(name="C", wonder_board="Ephesus", scores=ScoreBreakdownInput(military=1, money=0, wonder=0, culture=0, trade=0, guilds=0, science=0)),
        ],
    )

    summary = get_overall_summary(session)
    aggregates = get_player_aggregates(session)
    wonders = get_wonder_aggregates(session)

    assert summary.average_win_margin == pytest.approx(5.0)
    assert summary.closest_win_margin == 5
    assert aggregates[0].score_consistency == pytest.approx(0.0)
    assert wonders[0].wonder_board == "Alexandria"
    assert wonders[0].wins == 1
