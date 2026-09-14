"""Analytics service implementations."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime
from math import sqrt
from typing import Dict, Iterable, List, Optional

from sqlalchemy import case, func
from sqlalchemy.orm import Session, selectinload

from app.db.models import Game, GamePlayer, Player, ScoreBreakdown


@dataclass
class PlayerAggregate:
	name: str
	games_played: int
	wins: int
	average_score: float
	highest_score: int
	lowest_score: int
	win_rate: float
	score_consistency: float = 0.0


@dataclass
class WonderAggregate:
	wonder_board: str
	games_played: int
	wins: int
	average_score: float
	win_rate: float


@dataclass
class ScoreSummary:
	average_score: float
	highest_score: int
	lowest_score: int
	most_recent_game: Optional[datetime]
	games_count: int
	highest_player: Optional[str]
	lowest_player: Optional[str]
	average_win_margin: float = 0.0
	closest_win_margin: int = 0
	widest_win_margin: int = 0


@dataclass
class CategoryPreference:
	category: str
	highest_score_player: Optional[str]
	highest_score: int
	consistent_player: Optional[str]
	consistent_average: float
	above_average_rate: float
	secondary_consistent_player: Optional[str]
	secondary_consistent_average: float
	secondary_above_average_rate: float


def _player_stats_from_rows(rows: Iterable[tuple[str, int, int, int]]) -> Dict[str, List[int]]:
	result: Dict[str, List[int]] = defaultdict(list)
	for name, total_score, _, _ in rows:
		result[name].append(total_score)
	return result


def get_overall_summary(session: Session) -> ScoreSummary:
	average, most_recent = (
		session.query(
			func.avg(GamePlayer.total_score),
			func.max(Game.played_at),
		)
		.join(Game, GamePlayer.game_id == Game.id)
		.one()
	)

	highest_row = (
		session.query(Player.name, GamePlayer.total_score)
		.join(GamePlayer, GamePlayer.player_id == Player.id)
		.order_by(GamePlayer.total_score.desc(), Player.name.asc())
		.first()
	)

	lowest_row = (
		session.query(Player.name, GamePlayer.total_score)
		.join(GamePlayer, GamePlayer.player_id == Player.id)
		.order_by(GamePlayer.total_score.asc(), Player.name.asc())
		.first()
	)

	game_scores = session.query(GamePlayer.game_id, GamePlayer.total_score).all()
	scores_by_game: Dict[int, List[int]] = defaultdict(list)
	for game_id, total_score in game_scores:
		scores_by_game[game_id].append(int(total_score))
	win_margins = [
		sorted(scores, reverse=True)[0] - sorted(scores, reverse=True)[1]
		for scores in scores_by_game.values()
		if len(scores) >= 2
	]

	games_count = session.query(func.count(Game.id)).scalar() or 0

	return ScoreSummary(
		average_score=float(average) if average is not None else 0.0,
		highest_score=highest_row[1] if highest_row else 0,
		lowest_score=lowest_row[1] if lowest_row else 0,
		most_recent_game=most_recent,
		games_count=games_count,
		highest_player=highest_row[0] if highest_row else None,
		lowest_player=lowest_row[0] if lowest_row else None,
		average_win_margin=sum(win_margins) / len(win_margins) if win_margins else 0.0,
		closest_win_margin=min(win_margins) if win_margins else 0,
		widest_win_margin=max(win_margins) if win_margins else 0,
	)


def get_player_aggregates(session: Session) -> List[PlayerAggregate]:
	raw_rows = (
		session.query(Player.name, GamePlayer.total_score, GamePlayer.rank, GamePlayer.game_id)
		.join(GamePlayer, GamePlayer.player_id == Player.id)
		.all()
	)

	rows: List[tuple[str, int, int, int]] = [
		(name, int(total_score), int(rank), int(game_id))
		for name, total_score, rank, game_id in raw_rows
	]

	stats = _player_stats_from_rows(rows)
	win_counts = defaultdict(int)
	for name, _, rank, _ in rows:
		if rank == 1:
			win_counts[name] += 1

	aggregates: List[PlayerAggregate] = []
	for name, scores in stats.items():
		games_played = len(scores)
		wins = win_counts[name]
		win_rate = wins / games_played if games_played else 0.0
		mean_score = sum(scores) / games_played
		score_consistency = sqrt(sum((score - mean_score) ** 2 for score in scores) / games_played)
		aggregates.append(
			PlayerAggregate(
				name=name,
				games_played=games_played,
				wins=wins,
				average_score=mean_score,
				highest_score=max(scores),
				lowest_score=min(scores),
				win_rate=win_rate,
				score_consistency=score_consistency,
			)
		)

	return sorted(aggregates, key=lambda item: (-item.win_rate, -item.average_score, item.name))


def get_wonder_aggregates(session: Session) -> List[WonderAggregate]:
	rows = (
		session.query(GamePlayer.wonder_board, GamePlayer.total_score, GamePlayer.rank)
		.filter(GamePlayer.wonder_board.isnot(None), GamePlayer.wonder_board != "")
		.all()
	)
	by_wonder: Dict[str, List[tuple[int, int]]] = defaultdict(list)
	for wonder_board, total_score, rank in rows:
		by_wonder[wonder_board].append((int(total_score), int(rank)))

	aggregates = []
	for wonder_board, entries in by_wonder.items():
		games_played = len(entries)
		wins = sum(1 for _, rank in entries if rank == 1)
		aggregates.append(
			WonderAggregate(
				wonder_board=wonder_board,
				games_played=games_played,
				wins=wins,
				average_score=sum(score for score, _ in entries) / games_played,
				win_rate=wins / games_played,
			)
		)

	return sorted(aggregates, key=lambda item: (-item.win_rate, -item.average_score, item.wonder_board))


def get_recent_games(session: Session, limit: int = 10) -> List[dict]:
	query = session.query(Game).order_by(Game.played_at.desc()).limit(limit)

	recent_games: List[dict] = []
	for game in query:
		players = (
			session.query(GamePlayer)
			.options(selectinload(GamePlayer.player))
			.filter(GamePlayer.game_id == game.id)
			.order_by(GamePlayer.rank.asc())
			.all()
		)
		recent_games.append(
			{
				"id": game.id,
				"played_at": game.played_at,
				"notes": game.notes,
				"players": [
					{
						"name": gp.player.name if gp.player else "Unknown",
						"wonder_board": gp.wonder_board,
						"total_score": gp.total_score,
						"rank": gp.rank,
					}
					for gp in players
				],
			}
		)

	return recent_games


def get_category_preferences(session: Session) -> List[CategoryPreference]:
	preferences: List[CategoryPreference] = []

	for category in ScoreBreakdown.CATEGORY_FIELDS:
		column = getattr(ScoreBreakdown, category)

		highest_row = (
			session.query(Player.name, column)
			.join(GamePlayer, GamePlayer.player_id == Player.id)
			.join(ScoreBreakdown, ScoreBreakdown.game_player_id == GamePlayer.id)
			.order_by(column.desc(), Player.name.asc())
			.first()
		)

		highest_player: Optional[str]
		highest_score: int
		if highest_row and highest_row[1] is not None:
			highest_player = highest_row[0]
			highest_score = int(highest_row[1])
		else:
			highest_player = None
			highest_score = 0

		overall_avg_value = session.query(func.avg(column)).scalar()
		overall_avg = float(overall_avg_value) if overall_avg_value is not None else 0.0

		above_avg_case = case((column >= overall_avg, 1), else_=0)
		player_rows = (
			session.query(
				Player.name,
				func.count(ScoreBreakdown.id),
				func.avg(column),
				func.sum(above_avg_case),
			)
			.join(GamePlayer, GamePlayer.player_id == Player.id)
			.join(ScoreBreakdown, ScoreBreakdown.game_player_id == GamePlayer.id)
			.group_by(Player.id)
			.all()
		)

		consistent_player: Optional[str] = None
		consistent_average = 0.0
		above_average_rate = 0.0
		secondary_player: Optional[str] = None
		secondary_average = 0.0
		secondary_rate = 0.0

		consistent_candidates: List[tuple[float, float, int, str]] = []
		for name, games_played, avg_score, above_count in player_rows:
			games = int(games_played or 0)
			if games == 0:
				continue

			average = float(avg_score or 0.0)
			above_games = int(above_count or 0)
			rate = above_games / games if games else 0.0
			consistent_candidates.append((rate, average, games, name))

		consistent_candidates.sort(key=lambda item: (-item[0], -item[1], -item[2], item[3]))

		if consistent_candidates:
			first_rate, first_avg, _, first_name = consistent_candidates[0]
			consistent_player = first_name
			consistent_average = first_avg
			above_average_rate = first_rate

		if len(consistent_candidates) >= 2:
			second_rate, second_avg, _, second_name = consistent_candidates[1]
			secondary_player = second_name
			secondary_average = second_avg
			secondary_rate = second_rate

		preferences.append(
			CategoryPreference(
				category=category.title(),
				highest_score_player=highest_player,
				highest_score=highest_score,
				consistent_player=consistent_player,
				consistent_average=round(consistent_average, 2),
				above_average_rate=above_average_rate,
				secondary_consistent_player=secondary_player,
				secondary_consistent_average=round(secondary_average, 2),
				secondary_above_average_rate=secondary_rate,
			)
		)

	return preferences
