"""Figures del nou anàlisi; cada funció retorna una figura reutilitzable."""

import matplotlib.pyplot as plt
import pandas as pd


def _style_axis(axis, title: str, xlabel: str = "", ylabel: str = "") -> None:
    axis.set_title(title, loc="left", fontweight="bold")
    axis.set_xlabel(xlabel)
    axis.set_ylabel(ylabel)
    axis.grid(axis="y", alpha=0.2)
    axis.spines[["top", "right"]].set_visible(False)


def plot_season_trends(summary: pd.DataFrame):
    """Evolució conjunta de gols per partit i percentatge de victòries locals."""
    figure, left = plt.subplots(figsize=(11, 5.5))
    right = left.twinx()
    left.plot(summary["season"], summary["goals_per_match"], marker="o", color="#235789")
    right.plot(summary["season"], 100 * summary["home_win_rate"], marker="o", color="#f18f01")
    _style_axis(left, "Evolució de la lliga", "Temporada", "Gols per partit")
    right.set_ylabel("Victòries locals (%)")
    left.tick_params(axis="x", rotation=60)
    figure.tight_layout()
    return figure


def plot_home_advantage(summary: pd.DataFrame, minimum_matches: int = 100, limit: int = 15):
    """Equips amb més diferència entre punts per partit a casa i fora."""
    filtered = summary[summary["matches"] >= minimum_matches].nlargest(
        limit, "home_advantage_ppg"
    ).sort_values("home_advantage_ppg")
    figure, axis = plt.subplots(figsize=(9, 6))
    axis.barh(filtered["team"], filtered["home_advantage_ppg"], color="#f18f01")
    _style_axis(axis, f"Avantatge local (mínim {minimum_matches} partits)",
                "Diferència de punts per partit: casa − fora")
    figure.tight_layout()
    return figure


def plot_attack_defence(summary: pd.DataFrame, minimum_matches: int = 100):
    """Posiciono els equips segons producció ofensiva i solidesa defensiva."""
    filtered = summary[summary["matches"] >= minimum_matches]
    figure, axis = plt.subplots(figsize=(10, 7))
    sizes = 30 + 90 * filtered["seasons"] / filtered["seasons"].max()
    axis.scatter(filtered["goals_for_per_match"], filtered["goals_against_per_match"],
                 s=sizes, c=filtered["points_per_match"], cmap="viridis", alpha=0.85)
    labels = filtered.nlargest(min(15, len(filtered)), "points_per_match")
    for row in labels.itertuples():
        axis.annotate(row.team, (row.goals_for_per_match, row.goals_against_per_match),
                      xytext=(4, 3), textcoords="offset points", fontsize=8)
    axis.invert_yaxis()
    _style_axis(axis, f"Perfil ofensiu i defensiu (mínim {minimum_matches} partits)",
                "Gols marcats per partit", "Gols encaixats per partit (menys és millor)")
    figure.tight_layout()
    return figure


def plot_team_evolution(summary: pd.DataFrame, teams: list[str]):
    """Comparo punts per partit per temporada dels equips seleccionats."""
    figure, axis = plt.subplots(figsize=(11, 5.5))
    for team in teams:
        team_data = summary[summary["team"] == team]
        axis.plot(team_data["season"], team_data["points_per_match"], marker="o", label=team)
    _style_axis(axis, "Evolució del rendiment", "Temporada", "Punts per partit")
    axis.tick_params(axis="x", rotation=60)
    axis.legend(frameon=False, ncol=2)
    figure.tight_layout()
    return figure


def plot_head_to_head_history(matches: pd.DataFrame, team_a: str, team_b: str):
    """Mostro el balanç de resultats directes per temporada."""
    counts = pd.crosstab(matches["Season"], matches["result_for_a"]).reindex(
        columns=[team_a, "Empat", team_b], fill_value=0
    )
    figure, axis = plt.subplots(figsize=(11, 5.5))
    counts.plot.bar(
        stacked=True, ax=axis, color=["#235789", "#9ca3af", "#f18f01"], width=0.78
    )
    _style_axis(axis, "", "Temporada", "Partits")
    handles, labels = axis.get_legend_handles_labels()
    axis.get_legend().remove()
    figure.suptitle(
        f"Enfrontaments per temporada: {team_a} i {team_b}",
        x=0.06, y=0.98, ha="left", fontweight="bold",
    )
    figure.legend(
        handles, labels, loc="upper center", bbox_to_anchor=(0.5, 0.91),
        ncol=3, frameon=True, facecolor="white", edgecolor="#d1d5db",
        framealpha=1,
    )
    axis.tick_params(axis="x", rotation=60)
    figure.tight_layout(rect=(0, 0, 1, 0.84))
    return figure
