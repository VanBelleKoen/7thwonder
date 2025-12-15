"""Seed script for populating development data."""

from __future__ import annotations

from datetime import UTC, datetime

from app.db.models import Game, GamePlayer, Player, ScoreBreakdown
from app.db.session import session_scope


def run() -> None:
	"""Insert sample players and a single game for local exploration."""

	sample_players = [
		"Alex",
		"Jamie",
		"Sam",
	]

	with session_scope() as session:
		players = {}
		for name in sample_players:
			player = session.query(Player).filter_by(name=name).one_or_none()
			if player is None:
				player = Player(name=name)
				session.add(player)
			players[name] = player

		game = Game(played_at=datetime.now(UTC), notes="Sample seeded game")
		session.add(game)
		session.flush()

		sample_scores = {
			"Alex": {"military": 3, "money": 6, "wonder": 5, "culture": 8, "trade": 4, "guilds": 2, "science": 7},
			"Jamie": {"military": 6, "money": 3, "wonder": 4, "culture": 10, "trade": 6, "guilds": 1, "science": 5},
			"Sam": {"military": 2, "money": 5, "wonder": 7, "culture": 6, "trade": 3, "guilds": 4, "science": 6},
		}

		sorted_players = sorted(sample_scores.items(), key=lambda item: sum(item[1].values()), reverse=True)
		for rank, (name, categories) in enumerate(sorted_players, start=1):
			total = sum(categories.values())
			game_player = GamePlayer(
				game_id=game.id,
				player_id=players[name].id,
				total_score=total,
				rank=rank,
			)
			breakdown = ScoreBreakdown(**categories, total=total)
			game_player.breakdown = breakdown
			session.add(game_player)


if __name__ == "__main__":
	run()
