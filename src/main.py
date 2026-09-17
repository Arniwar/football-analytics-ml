"""Punt d'entrada de l'anàlisi validada de LaLiga 1995-96 a 2024-25."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt

import config
from analytics import (
    headline_metrics, season_summary, team_evolution, team_period_summary,
)
from data_validation import season_coverage, select_analysis_period
from exercises.ex1 import load_and_eda, plot_home_away_goals
from exercises.ex2 import plot_matches_team_total, total_matches
from exercises.ex3 import goal_distribution, plot_goal_ditribution
from exercises.ex4 import FTR, plot_FTR
from exercises.ex5 import add_points, fun_total_points, guanyador_historic
from exercises.ex6 import fun_total_goals
from exercises.ex7 import (
    assign_clusters, cluster_profiles, evaluate_cluster_counts, model_clusters,
    plot_clusters,
)
from visualizations import (
    plot_attack_defence, plot_home_advantage, plot_season_trends,
    plot_team_evolution,
)


def _save_figure(figure, name: str) -> None:
    """Deso una figura amb un nom estable i allibero memòria."""
    Path(config.IMG_PATH).mkdir(parents=True, exist_ok=True)
    figure.savefig(Path(config.IMG_PATH) / name, dpi=150, bbox_inches="tight")
    plt.close(figure)


def _print_core_analysis(data) -> None:
    """Executo els exercicis descriptius originals amb terminologia precisa."""
    print("\nANÀLISI DESCRIPTIVA")
    matches = total_matches(data)
    print("\nEquips amb més partits:")
    print(matches.head(10).to_string(index=False))
    plot_matches_team_total(matches)
    home_goals, away_goals = goal_distribution(data)
    plot_goal_ditribution(home_goals, away_goals)
    results = FTR(data)
    print("\nResultats dels partits:")
    print(results.to_string(index=False))
    plot_FTR(results)
    points, points_table = fun_total_points(add_points(data))
    leader = guanyador_historic(points_table)
    print(f"\nLíder per punts acumulats: {leader['team']} ({leader['points']} punts)")
    goals = fun_total_goals(data)
    print(f"Gols locals: {goals[0]}; visitants: {goals[1]}; totals: {goals[2]}")
    assert int(points.sum()) == 3 * len(data) - int(data["FTR"].eq("D").sum())


def _run_extended_analysis(data) -> tuple:
    """Genero els nous apartats i retorno resum d'equips i clustering."""
    teams = team_period_summary(data)
    seasons = season_summary(data)
    print("\nANÀLISI AMPLIADA")
    columns = [
        "team", "matches", "seasons", "points_per_match", "goals_for_per_match",
        "goals_against_per_match", "home_advantage_ppg", "ppg_std",
    ]
    print(teams[columns].head(10).round(3).to_string(index=False))
    _save_figure(plot_season_trends(seasons), "analysis_season_trends.png")
    _save_figure(plot_home_advantage(teams), "analysis_home_advantage.png")
    _save_figure(plot_attack_defence(teams), "analysis_attack_defence.png")
    evolution = team_evolution(data)
    leaders = teams.head(5)["team"].tolist()
    _save_figure(
        plot_team_evolution(evolution, leaders), "analysis_team_evolution.png"
    )
    evaluation = evaluate_cluster_counts(teams)
    print("\nAvaluació de KMeans:")
    print(evaluation.round(3).to_string(index=False))
    period = f"{data['Season'].min()} a {data['Season'].max()}"
    models = {clusters: model_clusters(teams, clusters, period=period) for clusters in (3, 4)}
    clustered = assign_clusters(teams, models[4])
    print("\nPerfils del model de 4 clústers:")
    print(cluster_profiles(clustered).round(3).to_string(index=False))
    _save_figure(
        plot_clusters(clustered, "goals_for_per_match", "points_per_match"),
        "analysis_clusters_attack.png",
    )
    _save_figure(
        plot_clusters(clustered, "goals_against_per_match", "points_per_match"),
        "analysis_clusters_defence.png",
    )
    return teams, evaluation


def main(include_incomplete: bool = False) -> None:
    """Valido, analitzo i genero els artefactes del projecte."""
    all_matches = load_and_eda(config.DATA_PATH)
    coverage = season_coverage(all_matches)
    print("COBERTURA DEL DATASET")
    print(coverage.to_string(index=False))
    data = select_analysis_period(all_matches, include_incomplete=include_incomplete)
    metrics = headline_metrics(data)
    excluded = len(all_matches) - len(data)
    print(
        f"\nPeríode: {metrics['period']}; {metrics['matches']} partits; "
        f"{metrics['seasons']} temporades; {excluded} partits exclosos."
    )
    plot_home_away_goals(data)
    _print_core_analysis(data)
    _run_extended_analysis(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Anàlisi històrica de LaLiga")
    parser.add_argument(
        "--include-incomplete", action="store_true",
        help="Inclou també les temporades incompletes del CSV.",
    )
    main(include_incomplete=parser.parse_args().include_incomplete)
