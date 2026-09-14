"""Game entry workflow implementation."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Iterable, List

from sqlalchemy.orm import Session

from app.db.models import Game, GamePlayer, Player, ScoreBreakdown
from app.schemas import GameEntryPayload, GameEntryPlayerResult, GameEntryResult

def _utc_now() -> datetime:
	return datetime.now(UTC)


def _ensure_utc(value: datetime | None) -> datetime:
	if value is None:
		return _utc_now()
	if value.tzinfo is None:
		return value.replace(tzinfo=UTC)
	return value.astimezone(UTC)


def _get_or_create_player(session: Session, name: str) -> Player:
	player = session.query(Player).filter(Player.name == name).one_or_none()
	if player is None:
		player = Player(name=name)
		session.add(player)
		session.flush([player])
	return player


def _create_game(session: Session, played_at: datetime | None, notes: str | None) -> Game:
	game = Game(played_at=_ensure_utc(played_at), notes=notes)
	session.add(game)
	session.flush([game])
	return game


def _assign_ranks(payload: Iterable[tuple[str, int]]) -> List[tuple[str, int, int]]:
	ranked_results: List[tuple[str, int, int]] = []
	previous_total: int | None = None
	current_rank = 0

	for index, (name, total) in enumerate(payload, start=1):
		if previous_total is None or total != previous_total:
			current_rank = index
			previous_total = total
		ranked_results.append((name, total, current_rank))

	return ranked_results


def record_game(session: Session, payload: GameEntryPayload) -> GameEntryResult:
	"""Persist a game and its per-player results."""

	game = _create_game(session, payload.played_at, payload.notes)

	ranked_payload = sorted(
		((player.name, player.scores.total(), player.scores, player.wonder_board) for player in payload.players),
		key=lambda item: item[1],
		reverse=True,
	)

	ranked_names = _assign_ranks((name, total) for name, total, _, _ in ranked_payload)
	rank_lookup = {name: rank for name, _, rank in ranked_names}

	results: List[GameEntryPlayerResult] = []
	for name, total, scores, wonder_board in ranked_payload:
		db_player = _get_or_create_player(session, name)
		game_player = GamePlayer(
			game_id=game.id,
			player_id=db_player.id,
			wonder_board=wonder_board,
			total_score=total,
			rank=rank_lookup[name],
		)

		breakdown = ScoreBreakdown(
			military=scores.military,
			money=scores.money,
			wonder=scores.wonder,
			culture=scores.culture,
			trade=scores.trade,
			guilds=scores.guilds,
			science=scores.science,
			total=total,
		)

		game_player.breakdown = breakdown
		session.add(game_player)

		results.append(
			GameEntryPlayerResult(
				name=name,
				total_score=total,
				rank=rank_lookup[name],
			)
		)

	session.flush()

	return GameEntryResult(game_id=game.id, played_at=game.played_at, players=results)
"""Game entry workflow placeholder."""
