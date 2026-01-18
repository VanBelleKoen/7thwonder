"""Chart generation utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Optional

import pandas as pd
import plotly.express as px

from app.services.analytics import PlayerAggregate

DEFAULT_PLOTS_DIR = Path(__file__).resolve().parent.parent / "static" / "plots"


def _ensure_output_dir(output_dir: Optional[Path] = None) -> Path:
	directory = output_dir or DEFAULT_PLOTS_DIR
	directory.mkdir(parents=True, exist_ok=True)
	return directory


def _save_figure(fig, filename: str, output_dir: Optional[Path] = None) -> Path:
	directory = _ensure_output_dir(output_dir)
	path = directory / filename
	fig.write_html(str(path), include_plotlyjs="cdn", full_html=False)
	return path

def render_player_extrema_bars(
	aggregates: Iterable[PlayerAggregate],
	*,
	output_dir: Optional[Path] = None,
) -> Optional[Path]:
	"""Render bar chart for highest and lowest scores per player."""

	data = []
	for item in aggregates:
		data.append({"name": item.name, "Score": item.highest_score, "Metric": "Highest"})
		data.append({"name": item.name, "Score": item.lowest_score, "Metric": "Lowest"})

	if not data:
		return None

	df = pd.DataFrame(data)
	fig = px.bar(df, x="name", y="Score", color="Metric", barmode="group", title="Player Score Extremes")
	fig.update_layout(xaxis_title="Player", yaxis_title="Score")
	return _save_figure(fig, "player_score_extremes.html", output_dir)


def render_player_score_distributions(
	games: Iterable[dict],
	*,
	output_dir: Optional[Path] = None,
) -> Optional[Path]:
	"""Render score distribution box plots per player across games."""

	rows = []
	for game in games:
		for player in game.get("players", []):
			rows.append({"name": player["name"], "score": player["total_score"]})

	if not rows:
		return None

	df = pd.DataFrame(rows)
	fig = px.box(df, x="name", y="score", color="name", title="Score Distribution by Player", points="all")
	fig.update_layout(xaxis_title="Player", yaxis_title="Score", showlegend=False)
	fig.update_traces(boxmean=True)
	return _save_figure(fig, "player_score_distribution.html", output_dir)
