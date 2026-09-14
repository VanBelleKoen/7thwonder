"""Pydantic schemas for request and response models."""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, Field, field_validator

from app.services.analytics import PlayerAggregate, ScoreSummary, WonderAggregate


class ScoreBreakdownInput(BaseModel):
	"""Incoming scores per Seven Wonders category."""

	military: int = Field(ge=-20, le=30)
	money: int = Field(ge=-10, le=30)
	wonder: int = Field(ge=-10, le=30)
	culture: int = Field(ge=-10, le=40)
	trade: int = Field(ge=-10, le=40)
	guilds: int = Field(ge=-10, le=30)
	science: int = Field(ge=-10, le=60)

	def total(self) -> int:
		return (
			self.military
			+ self.money
			+ self.wonder
			+ self.culture
			+ self.trade
			+ self.guilds
			+ self.science
		)


class PlayerScoreInput(BaseModel):
	"""Player record supplied during game entry."""

	name: str = Field(min_length=1)
	wonder_board: Optional[str] = Field(default=None, max_length=120)
	scores: ScoreBreakdownInput

	@field_validator("name")
	@classmethod
	def strip_name(cls, value: str) -> str:
		stripped = value.strip()
		if not stripped:
			raise ValueError("player name must not be empty")
		return stripped


class GameEntryPayload(BaseModel):
	"""Top-level payload accepted by the game entry workflow."""

	played_at: Optional[datetime] = None
	notes: Optional[str] = Field(default=None, max_length=2000)
	players: List[PlayerScoreInput]

	@field_validator("players")
	@classmethod
	def validate_players(cls, players: List[PlayerScoreInput]) -> List[PlayerScoreInput]:
		if len(players) < 3:
			raise ValueError("a game must include at least three players")
		names = [p.name.lower() for p in players]
		if len(set(names)) != len(names):
			raise ValueError("player names must be unique per game entry")
		return players


class GameEntryPlayerResult(BaseModel):
	"""Minimal response representation per player after persistence."""

	name: str
	total_score: int
	rank: int


class GameEntryResult(BaseModel):
	"""Returned after successfully recording a game."""

	game_id: int
	played_at: datetime
	players: List[GameEntryPlayerResult]


class ScoreSummaryResponse(BaseModel):
	"""API-friendly representation of score summary data."""

	average_score: float
	highest_score: int
	lowest_score: int
	most_recent_game: Optional[datetime]
	games_count: int
	highest_player: Optional[str]
	lowest_player: Optional[str]
	average_win_margin: float
	closest_win_margin: int
	widest_win_margin: int

	@classmethod
	def from_dataclass(cls, summary: ScoreSummary) -> "ScoreSummaryResponse":
		return cls(
			average_score=summary.average_score,
			highest_score=summary.highest_score,
			lowest_score=summary.lowest_score,
			most_recent_game=summary.most_recent_game,
			games_count=summary.games_count,
			highest_player=summary.highest_player,
			lowest_player=summary.lowest_player,
			average_win_margin=summary.average_win_margin,
			closest_win_margin=summary.closest_win_margin,
			widest_win_margin=summary.widest_win_margin,
		)


class PlayerAggregateResponse(BaseModel):
	"""API response model for per-player aggregates."""

	name: str
	games_played: int
	wins: int
	average_score: float
	highest_score: int
	lowest_score: int
	win_rate: float
	score_consistency: float

	@classmethod
	def from_dataclass(cls, aggregate: PlayerAggregate) -> "PlayerAggregateResponse":
		return cls(
			name=aggregate.name,
			games_played=aggregate.games_played,
			wins=aggregate.wins,
			average_score=aggregate.average_score,
			highest_score=aggregate.highest_score,
			lowest_score=aggregate.lowest_score,
			win_rate=aggregate.win_rate,
			score_consistency=aggregate.score_consistency,
		)


class WonderAggregateResponse(BaseModel):
	wonder_board: str
	games_played: int
	wins: int
	average_score: float
	win_rate: float

	@classmethod
	def from_dataclass(cls, aggregate: WonderAggregate) -> "WonderAggregateResponse":
		return cls(
			wonder_board=aggregate.wonder_board,
			games_played=aggregate.games_played,
			wins=aggregate.wins,
			average_score=aggregate.average_score,
			win_rate=aggregate.win_rate,
		)


class RecentGamePlayer(BaseModel):
	name: str
	wonder_board: Optional[str] = None
	total_score: int
	rank: int


class RecentGame(BaseModel):
	id: int
	played_at: datetime
	notes: Optional[str]
	players: List[RecentGamePlayer]
