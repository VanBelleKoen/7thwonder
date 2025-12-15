from datetime import datetime

from app.services.analytics import PlayerAggregate
from app.services.charts import render_player_extrema_bars, render_player_score_distributions


def test_chart_renderers(tmp_path):
    games = [
        {
            "id": 1,
            "played_at": datetime(2025, 12, 10, 20, 0, 0),
            "players": [
                {"name": "Alex", "total_score": 60},
                {"name": "Jamie", "total_score": 65},
                {"name": "Sam", "total_score": 55},
            ],
        },
        {
            "id": 2,
            "played_at": datetime(2025, 12, 11, 20, 0, 0),
            "players": [
                {"name": "Alex", "total_score": 62},
                {"name": "Jamie", "total_score": 58},
                {"name": "Sam", "total_score": 57},
            ],
        },
    ]

    aggregates = [
        PlayerAggregate(
            name="Alex",
            games_played=2,
            wins=1,
            average_score=61,
            highest_score=62,
            lowest_score=60,
            win_rate=0.5,
        ),
        PlayerAggregate(
            name="Jamie",
            games_played=2,
            wins=1,
            average_score=61.5,
            highest_score=65,
            lowest_score=58,
            win_rate=0.5,
        ),
    ]

    extrema_path = render_player_extrema_bars(aggregates, output_dir=tmp_path)
    assert extrema_path is not None and extrema_path.exists()

    distribution_path = render_player_score_distributions(games, output_dir=tmp_path)
    assert distribution_path is not None and distribution_path.exists()
