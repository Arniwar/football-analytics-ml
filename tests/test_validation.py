"""Regressions de qualitat, cobertura i càlculs del dataset de LaLiga."""

from pathlib import Path

import pandas as pd
import pytest

from data_validation import prepare_matches, season_coverage, select_analysis_period
from exercises.ex1 import load_and_eda
from exercises.ex2 import total_matches
from exercises.ex4 import FTR
from exercises.ex5 import add_points, fun_total_points
from exercises.ex6 import fun_total_goals, fun_total_goals_by_team


@pytest.fixture
def sample():
    """Tres partits amb els tres resultats possibles i un alias conegut."""
    return pd.DataFrame({
        "Season": ["1999-2000"] * 3,
        "Date": ["01-09-1999", "02-09-1999", "03-09-1999"],
        "HomeTeam": ["Villareal", "B", "C"],
        "AwayTeam": ["B", "C", "Villarreal"],
        "FTHG": [2, 1, 0], "FTAG": [0, 1, 3], "FTR": ["H", "D", "A"],
    })


def test_normalization_preserves_input_and_aggregates(sample):
    original = sample.copy(deep=True)
    data = prepare_matches(sample)
    pd.testing.assert_frame_equal(sample, original)
    assert set(data.Season) == {"1999-00"}
    assert pd.api.types.is_datetime64_any_dtype(data.Date)
    points, _ = fun_total_points(add_points(data))
    assert points.to_dict() == {"Villarreal": 6, "B": 1, "C": 1}
    assert total_matches(data).set_index("team").total_matches.to_dict() == {
        "Villarreal": 2, "B": 2, "C": 2,
    }
    assert fun_total_goals(data) == (3, 4, 7)
    _, _, goals = fun_total_goals_by_team(data)
    assert goals.set_index("team").total_goals.to_dict() == {"Villarreal": 5, "B": 1, "C": 1}


@pytest.mark.parametrize("column,value", [
    ("FTR", "X"), ("FTR", "D"), ("FTR", None),
    ("FTHG", -1), ("FTHG", 1.5), ("FTAG", float("inf")),
    ("Date", "31-02-1999"), ("Date", "01-09-2001"),
    ("Season", "1999-2001"), ("Season", "bad"),
    ("HomeTeam", "  "), ("HomeTeam", None), ("AwayTeam", "Villarreal"),
])
def test_invalid_matches_are_rejected(sample, column, value):
    sample[column] = sample[column].astype(object)
    sample.loc[0, column] = value
    with pytest.raises(ValueError):
        prepare_matches(sample)


def test_duplicates_after_alias_normalization(sample):
    duplicate = sample.iloc[[0]].copy()
    duplicate["HomeTeam"] = "Villarreal"
    with pytest.raises(ValueError, match="duplicats"):
        prepare_matches(pd.concat([sample, duplicate], ignore_index=True))


def test_missing_columns_and_empty_input(sample):
    with pytest.raises(ValueError, match="columnes"):
        prepare_matches(sample.drop(columns="FTHG"))
    with pytest.raises(ValueError, match="buit"):
        prepare_matches(sample.iloc[:0])


def test_points_and_absent_result_categories():
    data = pd.DataFrame({"FTR": ["H", "D", "A"]})
    result = add_points(data)
    assert list(zip(result.points_home, result.points_away)) == [(3, 0), (1, 1), (0, 3)]
    assert list(data.columns) == ["FTR"]
    counts = FTR(pd.DataFrame({"FTR": ["H"]})).set_index("resultat").num_partits
    assert counts.to_dict() == {"H": 1, "A": 0, "D": 0}
    assert FTR(pd.DataFrame({"FTR": []})).num_partits.sum() == 0
    for function in [add_points, FTR]:
        with pytest.raises(ValueError):
            function(pd.DataFrame({"FTR": ["X"]}))


def test_partial_season_is_explicit(sample):
    data = prepare_matches(sample)
    assert not season_coverage(data).complete.any()
    with pytest.raises(ValueError, match="període"):
        select_analysis_period(data)
    pd.testing.assert_frame_equal(select_analysis_period(data, include_incomplete=True), data)


def test_dataset_regression_and_conservation():
    path = Path(__file__).resolve().parents[1] / "src/data/LaLiga_Matches.csv"
    original_bytes = path.read_bytes()
    data = load_and_eda(str(path))
    coverage = season_coverage(data).set_index("season")
    assert len(data) == 11664
    assert len(set(data.HomeTeam) | set(data.AwayTeam)) == 47
    assert coverage.loc["1995-96", "matches"] == 462
    assert coverage.loc["1996-97", "matches"] == 462
    assert coverage.complete.sum() == 30
    assert coverage.loc["2025-26", "matches"] == 100
    assert not coverage.loc["2025-26", "complete"]
    complete = select_analysis_period(data)
    assert len(complete) == 11564
    assert complete.Season.max() == "2024-25"
    points, _ = fun_total_points(add_points(data))
    assert points["Villarreal"] == 1459
    assert points.sum() == 3 * len(data) - data.FTR.eq("D").sum()
    assert total_matches(data).total_matches.sum() == 2 * len(data)
    assert fun_total_goals_by_team(data)[2].total_goals.sum() == fun_total_goals(data)[2]
    assert path.read_bytes() == original_bytes
