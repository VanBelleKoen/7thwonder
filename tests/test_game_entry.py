from datetime import UTC, datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.models import Base, Game, GamePlayer, Player, ScoreBreakdown
from app.schemas import GameEntryPayload, PlayerScoreInput, ScoreBreakdownInput
from app.services.game_entry import record_game


def _build_test_session():
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    return TestingSession()


def test_record_game_persists_players_game_and_breakdowns() -> None:
    session = _build_test_session()

    payload = GameEntryPayload(
        played_at=datetime(2025, 12, 15, 18, 0, 0, tzinfo=UTC),
        notes="League night",
        players=[
            PlayerScoreInput(
                name="Alex",
                scores=ScoreBreakdownInput(
                    military=3,
                    money=4,
                    wonder=5,
                    culture=6,
                    trade=2,
                    guilds=1,
                    science=4,
                ),
            ),
            PlayerScoreInput(
                name="Jamie",
                scores=ScoreBreakdownInput(
                    military=6,
                    money=3,
                    wonder=4,
                    culture=5,
                    trade=3,
                    guilds=2,
                    science=5,
                ),
            ),
            PlayerScoreInput(
                name="Sam",
                scores=ScoreBreakdownInput(
                    military=2,
                    money=5,
                    wonder=6,
                    culture=4,
                    trade=1,
                    guilds=0,
                    science=3,
                ),
            ),
        ],
    )

    result = record_game(session, payload)
    session.commit()

    assert result.played_at == payload.played_at
    assert len(result.players) == 3
    assert result.players[0].rank == 1
    assert sorted(player.name for player in result.players) == ["Alex", "Jamie", "Sam"]

    players = session.query(Player).all()
    assert len(players) == 3

    games = session.query(Game).all()
    assert len(games) == 1

    game_players = session.query(GamePlayer).all()
    assert len(game_players) == 3

    breakdowns = session.query(ScoreBreakdown).all()
    assert len(breakdowns) == 3

    totals = {gp.player.name: gp.total_score for gp in game_players}
    assert totals["Jamie"] > totals["Alex"] > totals["Sam"]
