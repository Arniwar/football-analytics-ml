"""Verification of the simulated league and interactive dashboard."""

from io import BytesIO
from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from analytics import team_period_summary
from data_validation import prepare_matches, season_coverage, select_analysis_period
from simulation import CLUBS, export_csv, simulate
from study import home_rates, build_reference

SRC = Path(__file__).resolve().parents[1] / "src"


@pytest.fixture(scope="module", name="games")
def sample_games():
    """Generate one shared sample."""
    return simulate()


def test_repeatable(games):
    """Only the seed changes the results."""
    pd.testing.assert_frame_equal(games, simulate())
    assert not games.equals(simulate(100))
    assert set(games.HomeTeam) == set(games.AwayTeam) == set(CLUBS)


def test_calendar(games):
    """Check both venues and the number of matches per day."""
    coverage = season_coverage(games)
    assert coverage.matches.tolist() == [240] * 20 + [48]
    assert coverage.complete.tolist() == [True] * 20 + [False]
    partial = games[games.Season == "2050-51"]
    assert partial.HomeTeam.nunique() == partial.AwayTeam.nunique() == 16
    for _, fixtures in games.groupby("Date"):
        assert len(set(fixtures.HomeTeam) | set(fixtures.AwayTeam)) == 16
        assert len(fixtures) == 8


def test_team_totals_and_points(games):
    """Reconcile match and team totals."""
    full = select_analysis_period(games)
    teams = team_period_summary(full)
    assert len(teams) == 40
    assert teams.matches.sum() == 2 * len(full)
    assert teams.points.sum() == 3 * len(full) - full.FTR.eq("D").sum()
    assert teams.goals_for.sum() == teams.goals_against.sum()
    assert home_rates(full).matches.tolist() == [2400, 2400]


def test_export_provenance(games):
    """Verify the export label and selected period."""
    partial = games[games.Season == "2050-51"]
    exported = pd.read_csv(BytesIO(export_csv(partial)))
    assert exported.source.eq("SYNTHETIC").all()
    assert len(exported) == 48
    assert set(exported.HomeTeam) <= set(CLUBS)


def test_invalid_result_rejected(games):
    """Reject a score and outcome mismatch."""
    bad = games.iloc[:1].copy()
    bad["Date"] = bad.Date.dt.strftime("%d-%m-%Y")
    bad["FTR"] = "D" if bad.iloc[0].FTR != "D" else "H"
    with pytest.raises(ValueError, match="FTR"):
        prepare_matches(bad)


def test_stability_comes_from_simulation():
    """Recompute the complete synthetic study."""
    recorded = pd.read_json(SRC / "synthetic_stability.json")
    assert recorded.runs.sum() == 1000
    pd.testing.assert_frame_equal(recorded, build_reference(), check_dtype=False, atol=1e-6)


def test_dashboard():
    """Exercise both complete and partial periods."""
    app = AppTest.from_file(str(SRC / "app.py"), default_timeout=60).run()
    assert not app.exception
    assert len(app.tabs) == 6
    assert app.title[0].value == "Lliga simulada"
    assert any("DADES SINTÈTIQUES" in item.value for item in app.markdown)
    assert app.metric[0].value == "4,800"
    assert set(app.tabs[5].dataframe[0].value.HomeTeam) <= set(CLUBS)
    app.toggle[0].set_value(True).run()
    assert app.metric[0].value == "4,848"
    app.select_slider[0].set_value(("2050-51", "2050-51")).run()
    assert not app.exception
    assert app.metric[0].value == "48"
    assert "sintètic" in app.get("download_button")[0].label
    assert len(app.tabs[5].dataframe[0].value) == 48
