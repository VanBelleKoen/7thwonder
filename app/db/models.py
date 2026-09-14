"""ORM model declarations for the Seven Wonders domain."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import List, Optional

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """Base class for ORM models."""

def _utc_now() -> datetime:
    """Return a timezone-aware UTC timestamp."""

    return datetime.now(UTC)


class Player(Base):
    """A human participant who can join multiple games."""

    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )

    entries: Mapped[List[GamePlayer]] = relationship(
        "GamePlayer",
        back_populates="player",
        cascade="all, delete-orphan",
    )


class Game(Base):
    """A recorded Seven Wonders play session."""

    __tablename__ = "games"

    id: Mapped[int] = mapped_column(primary_key=True)
    played_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utc_now, nullable=False
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    entries: Mapped[List[GamePlayer]] = relationship(
        "GamePlayer",
        back_populates="game",
        cascade="all, delete-orphan",
    )


class GamePlayer(Base):
    """Participation record for a player in a specific game."""

    __tablename__ = "game_players"
    __table_args__ = (UniqueConstraint("game_id", "player_id", name="uq_game_player"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    game_id: Mapped[int] = mapped_column(
        ForeignKey("games.id", ondelete="CASCADE"), nullable=False
    )
    player_id: Mapped[int] = mapped_column(
        ForeignKey("players.id", ondelete="CASCADE"), nullable=False
    )
    wonder_board: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    total_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    rank: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    game: Mapped[Game] = relationship("Game", back_populates="entries")
    player: Mapped[Player] = relationship("Player", back_populates="entries")
    breakdown: Mapped[ScoreBreakdown] = relationship(
        "ScoreBreakdown",
        back_populates="game_player",
        uselist=False,
        cascade="all, delete-orphan",
    )


class ScoreBreakdown(Base):
    """Per-category scoring data for a player's game entry."""

    __tablename__ = "score_breakdowns"

    CATEGORY_FIELDS = (
        "military",
        "money",
        "wonder",
        "culture",
        "trade",
        "guilds",
        "science",
    )

    CATEGORY_BOUNDS = {
        "military": (-20, 30),
        "money": (-10, 30),
        "wonder": (-10, 30),
        "culture": (-10, 40),
        "trade": (-10, 40),
        "guilds": (-10, 30),
        "science": (-10, 60),
    }

    id: Mapped[int] = mapped_column(primary_key=True)
    game_player_id: Mapped[int] = mapped_column(
        ForeignKey("game_players.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    military: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    money: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    wonder: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    culture: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    trade: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    guilds: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    science: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    game_player: Mapped[GamePlayer] = relationship(
        "GamePlayer",
        back_populates="breakdown",
        lazy="joined",
    )

    def compute_category_sum(self) -> int:
        return sum(getattr(self, field, 0) for field in self.CATEGORY_FIELDS)


@event.listens_for(ScoreBreakdown, "before_insert")
@event.listens_for(ScoreBreakdown, "before_update")
def validate_score_total(_, __, target: ScoreBreakdown) -> None:
    for field, (minimum, maximum) in ScoreBreakdown.CATEGORY_BOUNDS.items():
        value = getattr(target, field, 0)
        if value is None:
            raise ValueError(f"score breakdown {field} must not be null")
        if value < minimum or value > maximum:
            raise ValueError(
                f"score breakdown {field} must be between {minimum} and {maximum}"
            )

    computed_total = target.compute_category_sum()
    if target.total in (None, 0):
        target.total = computed_total
    elif target.total != computed_total:
        raise ValueError("score breakdown total does not match component sum")

    game_player = target.game_player
    if game_player is not None:
        if game_player.total_score in (None, 0):
            game_player.total_score = computed_total
        elif game_player.total_score != computed_total:
            raise ValueError("game player total score must match breakdown total")
