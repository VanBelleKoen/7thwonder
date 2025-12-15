from datetime import UTC, datetime
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base
from app.db.session import get_session
from app.main import app
from app.schemas import GameEntryPayload, PlayerScoreInput, ScoreBreakdownInput
from app.services.game_entry import record_game


@pytest.fixture()
def test_client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        future=True,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    Base.metadata.create_all(engine)

    def override_get_session() -> Generator[Session, None, None]:
        session = TestingSessionLocal()
        try:
            yield session
            session.commit()
        finally:
            session.close()

    app.dependency_overrides[get_session] = override_get_session
    client = TestClient(app)
    app.state.testing_session_factory = TestingSessionLocal

    try:
        yield client
    finally:
        app.dependency_overrides.clear()
        if hasattr(app.state, "testing_session_factory"):
            delattr(app.state, "testing_session_factory")


def seed_game_for_tests(client: TestClient) -> None:
    session_factory = getattr(client.app.state, "testing_session_factory")
    session: Session = session_factory()
    try:
        payload = GameEntryPayload(
            played_at=datetime(2025, 12, 12, 20, 0, 0, tzinfo=UTC),
            notes="Integration test",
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
        record_game(session, payload)
        session.commit()
    finally:
        session.close()


def test_dashboard_and_form_routes(test_client: TestClient) -> None:
    seed_game_for_tests(test_client)

    response = test_client.get("/")
    assert response.status_code == 200
    assert "Overall Summary" in response.text
    assert "Category Preferences" in response.text

    form_response = test_client.get("/games/new")
    assert form_response.status_code == 200
    assert "Record a New Game" in form_response.text
    assert 'select name="player_name"' in form_response.text
    assert "Create New Player" in form_response.text

    post_data = {
        "notes": "Weekend session",
        "player_name": ["Alex", "Jamie", "Sam"],
        "military": ["3", "6", "2"],
        "money": ["4", "3", "5"],
        "wonder": ["5", "4", "6"],
        "culture": ["6", "5", "4"],
        "trade": ["2", "3", "1"],
        "guilds": ["1", "2", "0"],
        "science": ["4", "5", "3"],
    }

    submit_response = test_client.post("/games/new", data=post_data, follow_redirects=False)
    assert submit_response.status_code == 303
    assert submit_response.headers["location"].endswith("/\u003fnew_game=1")


def test_analytics_endpoints(test_client: TestClient) -> None:
    seed_game_for_tests(test_client)

    summary_response = test_client.get("/api/analytics/summary")
    assert summary_response.status_code == 200
    assert summary_response.json()["highest_score"] > 0
    assert summary_response.json()["games_count"] >= 1

    players_response = test_client.get("/api/analytics/players")
    assert players_response.status_code == 200
    assert len(players_response.json()) == 3

    recent_games_response = test_client.get("/api/analytics/recent-games")
    assert recent_games_response.status_code == 200
    assert len(recent_games_response.json()) >= 1


def test_create_new_player_flow(test_client: TestClient) -> None:
    response = test_client.post("/players", data={"new_player_name": "Morgan"}, follow_redirects=False)
    assert response.status_code == 303
    redirect_location = response.headers["location"]
    assert "/games/new" in redirect_location
    assert "player_added=Morgan" in redirect_location

    follow_response = test_client.get(redirect_location)
    assert follow_response.status_code == 200
    assert 'alert alert-success">Player ' in follow_response.text
    assert '<option value="Morgan"' in follow_response.text
