"""Mètriques descriptives reutilitzables per a la consola i la interfície."""

import numpy as np
import pandas as pd

from data_validation import validate_results

RESULT_LABELS = {"H": "Victòria local", "D": "Empat", "A": "Victòria visitant"}


def add_points(data):
    """Aplico el sistema de puntuació 3-1-0."""
    validate_results(data)
    return data.assign(points_home=data.FTR.map({"H": 3, "D": 1, "A": 0}),
                       points_away=data.FTR.map({"H": 0, "D": 1, "A": 3}))


def _team_match_rows(data: pd.DataFrame) -> pd.DataFrame:
    """Transformo cada partit en una fila per cadascun dels dos equips."""
    scored = add_points(data)
    home = pd.DataFrame({
        "season": data["Season"], "team": data["HomeTeam"],
        "matches": 1, "home_matches": 1, "away_matches": 0,
        "wins": data["FTR"].eq("H").astype(int),
        "draws": data["FTR"].eq("D").astype(int),
        "losses": data["FTR"].eq("A").astype(int),
        "points": scored["points_home"],
        "home_points": scored["points_home"],
        "away_points": 0, "goals_for": data["FTHG"],
        "goals_against": data["FTAG"],
        "clean_sheets": data["FTAG"].eq(0).astype(int),
    })
    away = pd.DataFrame({
        "season": data["Season"], "team": data["AwayTeam"],
        "matches": 1, "home_matches": 0, "away_matches": 1,
        "wins": data["FTR"].eq("A").astype(int),
        "draws": data["FTR"].eq("D").astype(int),
        "losses": data["FTR"].eq("H").astype(int),
        "points": scored["points_away"],
        "home_points": 0,
        "away_points": scored["points_away"],
        "goals_for": data["FTAG"], "goals_against": data["FTHG"],
        "clean_sheets": data["FTHG"].eq(0).astype(int),
    })
    return pd.concat([home, away], ignore_index=True)


def _add_rates(summary: pd.DataFrame) -> pd.DataFrame:
    """Afegeixo taxes comparables sense convertir absències en zeros."""
    result = summary.copy()
    result["goal_difference"] = result["goals_for"] - result["goals_against"]
    per_match = {
        "points_per_match": "points", "goals_for_per_match": "goals_for",
        "goals_against_per_match": "goals_against",
        "goal_difference_per_match": "goal_difference",
        "win_rate": "wins", "draw_rate": "draws", "loss_rate": "losses",
        "clean_sheet_rate": "clean_sheets",
    }
    for output, source in per_match.items():
        result[output] = result[source] / result["matches"]
    result["home_points_per_match"] = (
        result["home_points"] / result["home_matches"].replace(0, np.nan)
    )
    result["away_points_per_match"] = (
        result["away_points"] / result["away_matches"].replace(0, np.nan)
    )
    result["home_advantage_ppg"] = (
        result["home_points_per_match"] - result["away_points_per_match"]
    )
    return result


def team_season_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Retorno rendiment de cada equip en cada temporada en què va participar."""
    rows = _team_match_rows(data)
    numeric = [column for column in rows.columns if column not in ("season", "team")]
    summary = rows.groupby(["season", "team"], as_index=False)[numeric].sum()
    return _add_rates(summary).sort_values(["season", "points"], ascending=[True, False])


def team_period_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Agrego el període i conservo participació i taxes per partit."""
    by_season = team_season_summary(data)
    totals = by_season.groupby("team", as_index=False)[[
        "matches", "home_matches", "away_matches", "wins", "draws", "losses",
        "points", "home_points", "away_points", "goals_for", "goals_against",
        "clean_sheets",
    ]].sum()
    participation = by_season.groupby("team").agg(
        seasons=("season", "nunique"), first_season=("season", "min"),
        last_season=("season", "max"), ppg_std=("points_per_match", "std"),
        best_ppg=("points_per_match", "max"), worst_ppg=("points_per_match", "min"),
    ).reset_index()
    result = _add_rates(totals).merge(participation, on="team", how="left")
    result["ppg_std"] = result["ppg_std"].fillna(0.0)
    return result.sort_values(
        ["points_per_match", "matches"], ascending=[False, False]
    ).reset_index(drop=True)


def season_summary(data: pd.DataFrame) -> pd.DataFrame:
    """Resumeixo gols i resultats de lliga per temporada."""
    grouped = data.groupby("Season")
    summary = grouped.agg(
        matches=("FTR", "size"), home_goals=("FTHG", "sum"),
        away_goals=("FTAG", "sum"), home_goal_mean=("FTHG", "mean"),
        away_goal_mean=("FTAG", "mean"),
    ).reset_index().rename(columns={"Season": "season"})
    counts = pd.crosstab(data["Season"], data["FTR"]).reindex(
        columns=["H", "D", "A"], fill_value=0
    )
    for code, name in [("H", "home_win_rate"), ("D", "draw_rate"), ("A", "away_win_rate")]:
        summary[name] = summary["season"].map(counts[code]) / summary["matches"]
    summary["goals_per_match"] = (
        summary["home_goals"] + summary["away_goals"]
    ) / summary["matches"]
    return summary


def team_evolution(data: pd.DataFrame, teams: list[str] | None = None) -> pd.DataFrame:
    """Retorno l'evolució i el canvi interanual només quan hi ha participació."""
    summary = team_season_summary(data)
    if teams:
        summary = summary[summary["team"].isin(teams)].copy()
    summary["season_start"] = summary["season"].str[:4].astype(int)
    consecutive = summary.groupby("team")["season_start"].diff().eq(1)
    summary["ppg_change"] = summary.groupby("team")["points_per_match"].diff().where(consecutive)
    return summary


def headline_metrics(data: pd.DataFrame) -> dict[str, float | int | str]:
    """Indicadors generals per al resum executiu i el dashboard."""
    seasons = data["Season"].nunique()
    teams = len(set(data["HomeTeam"]) | set(data["AwayTeam"]))
    return {
        "matches": len(data), "seasons": seasons, "teams": teams,
        "goals": int(data["FTHG"].sum() + data["FTAG"].sum()),
        "goals_per_match": float((data["FTHG"] + data["FTAG"]).mean()),
        "home_win_rate": float(data["FTR"].eq("H").mean()),
        "period": f"{data['Season'].min()} – {data['Season'].max()}",
    }


def head_to_head(data: pd.DataFrame, team_a: str, team_b: str) -> tuple[pd.DataFrame, dict]:
    """Retorno els duels entre dos equips i el balanç des de la perspectiva d'A."""
    if team_a == team_b:
        raise ValueError("Cal seleccionar dos equips diferents.")
    teams = set(data["HomeTeam"]) | set(data["AwayTeam"])
    unknown = sorted({team_a, team_b} - teams)
    if unknown:
        raise ValueError(f"Equips desconeguts en el període actiu: {unknown}")
    mask = (
        data["HomeTeam"].isin([team_a, team_b])
        & data["AwayTeam"].isin([team_a, team_b])
    )
    matches = data.loc[mask].sort_values("Date").copy()
    team_a_home = matches["HomeTeam"].eq(team_a)
    matches["team_a_goals"] = matches["FTHG"].where(team_a_home, matches["FTAG"])
    matches["team_b_goals"] = matches["FTAG"].where(team_a_home, matches["FTHG"])
    matches["result_for_a"] = "Empat"
    matches.loc[matches["team_a_goals"] > matches["team_b_goals"], "result_for_a"] = team_a
    matches.loc[matches["team_a_goals"] < matches["team_b_goals"], "result_for_a"] = team_b
    summary = {
        "matches": len(matches),
        "team_a_wins": int(matches["result_for_a"].eq(team_a).sum()),
        "draws": int(matches["result_for_a"].eq("Empat").sum()),
        "team_b_wins": int(matches["result_for_a"].eq(team_b).sum()),
        "team_a_goals": int(matches["team_a_goals"].sum()),
        "team_b_goals": int(matches["team_b_goals"].sum()),
    }
    return matches, summary
