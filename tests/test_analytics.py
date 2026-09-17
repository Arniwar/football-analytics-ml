"""Proves dels nous apartats descriptius i del clustering revisat."""

from pathlib import Path

import pandas as pd
import pytest

import config
from analytics import (
    head_to_head, headline_metrics, season_summary, team_evolution,
    team_period_summary, team_season_summary,
)
from data_validation import select_analysis_period
from exercises.ex1 import load_and_eda
from exercises.ex7 import (
    CLUSTER_FEATURES, assign_clusters, cluster_profiles, evaluate_cluster_counts,
    model_clusters, predict_new_team_cluster,
)
from visualizations import plot_head_to_head_history


@pytest.fixture(scope="module")
def matches():
    return select_analysis_period(load_and_eda(config.DATA_PATH))


def test_team_season_accounting(matches):
    summary = team_season_summary(matches)
    assert summary["matches"].sum() == 2 * len(matches)
    assert summary["goals_for"].sum() == int(matches["FTHG"].sum() + matches["FTAG"].sum())
    assert (summary["wins"] + summary["draws"] + summary["losses"]).equals(summary["matches"])
    assert summary.groupby("season")["team"].nunique().loc["1995-96"] == 22
    assert summary.groupby("season")["team"].nunique().loc["2024-25"] == 20


def test_period_rates_and_absences(matches):
    summary = team_period_summary(matches).set_index("team")
    assert len(summary) == 47
    assert summary.loc["Barcelona", "matches"] == 1148
    assert summary.loc["Villarreal", "points"] == 1439
    assert summary.loc["Villarreal", "seasons"] == 25
    assert summary.loc["Barcelona", "points_per_match"] == pytest.approx(
        summary.loc["Barcelona", "points"] / summary.loc["Barcelona", "matches"]
    )
    assert (summary["goals_for_per_match"] >= 0).all()
    assert (summary["goals_against_per_match"] >= 0).all()


def test_season_and_headline_summaries(matches):
    seasons = season_summary(matches)
    assert len(seasons) == 30
    assert seasons.matches.sum() == len(matches)
    assert (seasons[["home_win_rate", "draw_rate", "away_win_rate"]].sum(axis=1)
            .round(12).eq(1).all())
    metrics = headline_metrics(matches)
    assert metrics["matches"] == 11564
    assert metrics["seasons"] == 30
    assert metrics["teams"] == 47
    assert metrics["period"] == "1995-96 – 2024-25"


def test_evolution_does_not_fill_absent_seasons(matches):
    evolution = team_evolution(matches, ["Villarreal"])
    assert len(evolution) == 25
    assert "1997-98" not in evolution["season"].tolist()
    assert pd.isna(evolution.iloc[0]["ppg_change"])
    first_return = evolution[evolution["season"] == "2000-01"].iloc[0]
    assert pd.isna(first_return["ppg_change"])


def test_clustering_evaluation_and_profiles(matches, tmp_path, monkeypatch):
    teams = team_period_summary(matches)
    evaluation = evaluate_cluster_counts(teams)
    assert evaluation["clusters"].tolist() == [2, 3, 4, 5, 6]
    assert evaluation["silhouette"].between(-1, 1).all()
    assert (evaluation["smallest_cluster"] >= 1).all()
    model = model_clusters(teams, 4, save=False, period="test")
    assert model["features"] == CLUSTER_FEATURES
    assigned = assign_clusters(teams, model)
    assert assigned["cluster"].nunique() == 4
    assert assigned["performance_tier"].min() == 1
    assert assigned["performance_tier"].max() == 4
    assert cluster_profiles(assigned)["teams"].sum() == 47
    shuffled = assign_clusters(teams.sample(frac=1, random_state=1), model)
    expected = assigned.set_index("team")["cluster"].sort_index()
    actual = shuffled.set_index("team")["cluster"].sort_index()
    pd.testing.assert_series_equal(actual, expected)
    monkeypatch.setattr(config, "MODEL_PATH", str(tmp_path))
    saved = model_clusters(teams, 4, period="test")
    sample = teams.iloc[[0]][saved["features"]]
    predicted = predict_new_team_cluster(str(Path(tmp_path) / "model_4.pkl"), sample)
    assert predicted == int(saved["kmeans"].predict(saved["scaler"].transform(sample))[0])


def test_clustering_rejects_invalid_input(matches):
    teams = team_period_summary(matches)
    with pytest.raises(ValueError, match="variables"):
        model_clusters(teams.drop(columns="points_per_match"), 4, save=False)
    invalid = teams.copy()
    invalid.loc[0, "points_per_match"] = None
    with pytest.raises(ValueError, match="nuls"):
        model_clusters(invalid, 4, save=False)
    with pytest.raises(ValueError, match="nombre"):
        model_clusters(teams, 1, save=False)


def test_head_to_head_balance(matches):
    """El balanç directe reconcilia partits, resultats i gols."""
    duels, summary = head_to_head(matches, "Barcelona", "Real Madrid")
    assert len(duels) == 60
    assert summary["matches"] == 60
    assert summary["team_a_wins"] + summary["draws"] + summary["team_b_wins"] == 60
    assert summary["team_a_goals"] == int(duels["team_a_goals"].sum())
    assert summary["team_b_goals"] == int(duels["team_b_goals"].sum())
    figure = plot_head_to_head_history(duels, "Barcelona", "Real Madrid")
    assert len(figure.legends) == 1
    assert figure.axes[0].get_legend() is None
    assert [text.get_text() for text in figure.legends[0].get_texts()] == [
        "Barcelona", "Empat", "Real Madrid"
    ]
    with pytest.raises(ValueError, match="diferents"):
        head_to_head(matches, "Barcelona", "Barcelona")
    with pytest.raises(ValueError, match="desconeguts"):
        head_to_head(matches, "Barcelona", "Equip inexistent")
