"""Interfície Streamlit per explorar l'anàlisi validada de LaLiga."""

import matplotlib

matplotlib.use("Agg")

import pandas as pd
import streamlit as st

import config
from analytics import (
    head_to_head, headline_metrics, season_summary, team_evolution,
    team_period_summary,
)
from data_validation import season_coverage
from exercises.ex1 import load_and_eda
from exercises.ex7 import (
    assign_clusters, cluster_profiles, evaluate_cluster_counts, model_clusters,
    plot_clusters,
)
from visualizations import (
    plot_attack_defence, plot_home_advantage, plot_season_trends,
    plot_head_to_head_history, plot_team_evolution,
)

st.set_page_config(page_title="LaLiga · 30 temporades", page_icon="⚽", layout="wide")
st.markdown("""
<style>
    .block-container {max-width: 1250px; padding-top: 2rem;}
    [data-testid="stMetric"] {
      background:var(--secondary-background-color);
      border:1px solid color-mix(in srgb, var(--text-color) 18%, transparent);
      padding:1rem;
      border-radius:14px;
    }
    [data-testid="stMetricLabel"],
    [data-testid="stMetricValue"],
    [data-testid="stMetricDelta"] {color:var(--text-color);}
    h1, h2, h3 {letter-spacing:-0.02em;}
    .period-note {color:var(--text-color); opacity:0.72; margin-top:-0.6rem;}
</style>
""", unsafe_allow_html=True)


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Carrego una vegada el CSV validat i la seva cobertura."""
    matches = load_and_eda(config.DATA_PATH)
    return matches, season_coverage(matches)


def show_metrics(data: pd.DataFrame) -> None:
    """Mostro indicadors generals del filtre actiu."""
    metrics = headline_metrics(data)
    columns = st.columns(5)
    values = [
        ("Partits", f"{metrics['matches']:,}"), ("Temporades", metrics["seasons"]),
        ("Equips", metrics["teams"]), ("Gols", f"{metrics['goals']:,}"),
        ("Gols / partit", f"{metrics['goals_per_match']:.2f}"),
    ]
    for column, (label, value) in zip(columns, values):
        column.metric(label, value)


def show_overview(data: pd.DataFrame) -> None:
    """Resum de lliga i classificació normalitzada."""
    show_metrics(data)
    teams = team_period_summary(data)
    left, right = st.columns([1.2, 1])
    with left:
        st.pyplot(plot_season_trends(season_summary(data)), clear_figure=True)
    with right:
        st.subheader("Rendiment del període")
        table = teams[[
            "team", "matches", "seasons", "points", "points_per_match",
            "goals_for_per_match", "goals_against_per_match",
        ]].copy()
        table.columns = [
            "Equip", "Partits", "Temporades", "Punts", "Punts/partit",
            "Gols/partit", "Gols encaixats/partit",
        ]
        st.dataframe(table.round(2), hide_index=True, width="stretch", height=460)
    st.caption(
        "Els totals descriuen acumulació; les taxes per partit permeten comparar "
        "equips amb diferent nombre de temporades a Primera."
    )


def show_team_comparison(data: pd.DataFrame) -> None:
    """Comparació temporal i de localia entre equips."""
    teams = team_period_summary(data)
    options = teams["team"].tolist()
    defaults = [team for team in ["Barcelona", "Real Madrid", "Ath Madrid"] if team in options]
    selected = st.multiselect("Equips a comparar", options, default=defaults, max_selections=6)
    if not selected:
        st.info("Selecciona almenys un equip.")
        return
    evolution = team_evolution(data, selected)
    st.pyplot(plot_team_evolution(evolution, selected), clear_figure=True)
    comparison = teams[teams["team"].isin(selected)][[
        "team", "matches", "seasons", "points_per_match", "goals_for_per_match",
        "goals_against_per_match", "home_points_per_match", "away_points_per_match",
        "home_advantage_ppg", "ppg_std",
    ]].copy()
    st.dataframe(comparison.round(3), hide_index=True, width="stretch")
    st.caption(
        "La desviació dels punts per partit mesura la variació entre les temporades "
        "en què l'equip va participar; una absència no s'interpreta com a zero."
    )


def show_patterns(data: pd.DataFrame) -> None:
    """Apartats de localia i perfils ofensius/defensius."""
    teams = team_period_summary(data)
    maximum = max(20, int(teams["matches"].max()))
    minimum = st.slider("Mínim de partits per mostrar un equip", 20, maximum, min(100, maximum))
    left, right = st.columns(2)
    with left:
        st.pyplot(plot_home_advantage(teams, minimum_matches=minimum), clear_figure=True)
    with right:
        st.pyplot(plot_attack_defence(teams, minimum_matches=minimum), clear_figure=True)
    st.caption(
        "La relació entre dues variables no implica causalitat. La capacitat dels "
        "estadis no s'utilitza perquè no disposa d'una sèrie històrica documentada."
    )


def show_head_to_head(data: pd.DataFrame) -> None:
    """Explorador de duels directes dins del període actiu."""
    teams = sorted(set(data["HomeTeam"]) | set(data["AwayTeam"]))
    default_a = teams.index("Barcelona") if "Barcelona" in teams else 0
    default_b = teams.index("Real Madrid") if "Real Madrid" in teams else min(1, len(teams) - 1)
    first, second = st.columns(2)
    team_a = first.selectbox("Primer equip", teams, index=default_a)
    opponents = [team for team in teams if team != team_a]
    preferred_b = "Real Madrid" if "Real Madrid" in opponents else opponents[0]
    if team_a == "Real Madrid" and "Barcelona" in opponents:
        preferred_b = "Barcelona"
    team_b = second.selectbox(
        "Segon equip", opponents,
        index=opponents.index(preferred_b) if preferred_b in opponents else 0,
    )
    matches, summary = head_to_head(data, team_a, team_b)
    metrics = st.columns(5)
    values = [
        ("Partits", summary["matches"]),
        (f"Victòries {team_a}", summary["team_a_wins"]),
        ("Empats", summary["draws"]),
        (f"Victòries {team_b}", summary["team_b_wins"]),
        ("Gols", f"{summary['team_a_goals']} – {summary['team_b_goals']}"),
    ]
    for column, (label, value) in zip(metrics, values):
        column.metric(label, value)
    if matches.empty:
        st.info("No hi ha enfrontaments entre aquests equips en el període actiu.")
        return
    st.pyplot(plot_head_to_head_history(matches, team_a, team_b), clear_figure=True)
    table = matches[[
        "Season", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "result_for_a",
    ]].sort_values("Date", ascending=False).copy()
    table.columns = ["Temporada", "Data", "Local", "Visitant", "Gols local",
                     "Gols visitant", "Guanyador"]
    table["Data"] = table["Data"].dt.strftime("%d/%m/%Y")
    st.dataframe(table, hide_index=True, width="stretch", height=430)
    st.caption(
        "El balanç només inclou temporades del filtre global en què tots dos equips "
        "van coincidir a Primera Divisió."
    )


def show_clusters(data: pd.DataFrame) -> None:
    """Entrenament exploratori controlat pel filtre actiu."""
    teams = team_period_summary(data)
    evaluation = evaluate_cluster_counts(teams)
    recommended = int(evaluation.loc[evaluation["silhouette"].idxmax(), "clusters"])
    clusters = st.slider("Nombre de clústers", 2, 6, 4)
    st.caption(
        f"Silhouette més alt amb aquest filtre: k={recommended}. Es manté l'opció "
        "de 4 grups per comparar amb l'exercici original."
    )
    model = model_clusters(
        teams, clusters, save=False,
        period=f"{data['Season'].min()} a {data['Season'].max()}",
    )
    clustered = assign_clusters(teams, model)
    left, right = st.columns([1.35, 1])
    with left:
        st.pyplot(
            plot_clusters(clustered, "goals_for_per_match", "points_per_match"),
            clear_figure=True,
        )
    with right:
        st.subheader("Validació de k")
        st.dataframe(evaluation.round(3), hide_index=True, width="stretch")
        st.subheader("Perfils")
        st.dataframe(
            cluster_profiles(clustered).round(3), hide_index=True, width="stretch"
        )
    display = clustered[[
        "team", "performance_tier", "matches", "points_per_match",
        "goals_for_per_match", "goals_against_per_match",
    ]].sort_values(["performance_tier", "points_per_match"], ascending=False)
    st.dataframe(display.round(3), hide_index=True, width="stretch")
    st.caption(
        "Els nivells ordenen els clústers per la mitjana de punts per partit. "
        "Són perfils descriptius, no prediccions de resultats futurs."
    )


def main() -> None:
    """Construeixo la navegació i aplico un únic filtre temporal global."""
    matches, coverage = load_data()
    st.title("LaLiga, trenta temporades en dades")
    st.markdown(
        "<p class='period-note'>Resultats validats de 1995-96 a 2024-25, "
        "amb 2025-26 disponible com a temporada parcial.</p>", unsafe_allow_html=True,
    )
    with st.sidebar:
        st.header("Filtres")
        include_partial = st.toggle("Permetre temporada parcial 2025-26", value=False)
        available = coverage.loc[
            coverage["complete"] | include_partial, "season"
        ].tolist()
        start, end = st.select_slider(
            "Període", options=available, value=(available[0], available[-1])
        )
        start_index, end_index = available.index(start), available.index(end)
        selected_seasons = available[start_index:end_index + 1]
        st.caption("Tots els càlculs i gràfics utilitzen aquest mateix filtre.")
    filtered = matches[matches["Season"].isin(selected_seasons)].copy()
    st.caption(f"Període actiu: {start} – {end} · {len(filtered):,} partits")
    tabs = st.tabs(["Resum", "Equips", "Duels", "Patrons", "Clústers", "Dades"])
    with tabs[0]:
        show_overview(filtered)
    with tabs[1]:
        show_team_comparison(filtered)
    with tabs[2]:
        show_head_to_head(filtered)
    with tabs[3]:
        show_patterns(filtered)
    with tabs[4]:
        show_clusters(filtered)
    with tabs[5]:
        st.dataframe(filtered, hide_index=True, width="stretch", height=600)
        st.download_button(
            "Descarregar selecció CSV", filtered.to_csv(index=False).encode("utf-8"),
            "laliga_seleccio.csv", "text/csv",
        )


if __name__ == "__main__":
    main()
