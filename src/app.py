"""Interfície Streamlit per explorar l'anàlisi validada de la lliga fictícia."""

from base64 import b64encode
from inspect import signature
from pathlib import Path

import pandas as pd
import streamlit as st

import dashboard_charts as charts
from analytics import head_to_head, headline_metrics, team_evolution, team_period_summary
from data_validation import available_seasons, season_coverage
from simulation import simulate, export_csv
from clustering import assign_clusters, cluster_profiles, evaluate_cluster_counts, model_clusters

SRC = Path(__file__).resolve().parent
LABELS = {
    "team": "Equip", "matches": "Partits", "seasons": "Temporades", "points": "Punts",
    "points_per_match": "Punts / partit", "goals_for_per_match": "GF / partit",
    "goals_against_per_match": "GC / partit", "home_points_per_match": "Punts / partit a casa",
    "away_points_per_match": "Punts / partit fora", "home_advantage_ppg": "Diferència",
    "ppg_std": "Desv. típica", "performance_tier": "Nivell", "teams": "Equips",
}
st.set_page_config(page_title="Lliga simulada", page_icon="⚽", layout="wide")
pitch = b64encode((SRC / "pitch.svg").read_bytes()).decode()
css = (SRC / "dashboard.css").read_text(encoding="utf-8")
st.markdown("<style>" + css.replace("PITCH", "data:image/svg+xml;base64," + pitch) +
            "</style>", unsafe_allow_html=True)


def note(text, style="rule"):
    """Text editorial. Les dades dinàmiques aquí són quantitats calculades."""
    st.markdown(f'<div class="{style}">{text}</div>', unsafe_allow_html=True)


def chart(spec):
    """Mantinc els colors del tema i l'amplada disponible."""
    spec = spec.configure_view(stroke=None).configure_axis(
        labelFontSize=12, titleFontSize=12, titlePadding=10, labelPadding=6
    )
    # Streamlit 1.40 només admet use_container_width.
    if "width" in signature(st.altair_chart).parameters:
        st.altair_chart(spec, width="stretch")
    else:
        st.altair_chart(spec, use_container_width=True)


def table(data, columns, height=None):
    """Format comú de les taules de rendiment."""
    st.dataframe(data[columns].rename(columns=LABELS).round(3), hide_index=True,
                 **({"height": height} if height else {}))


@st.cache_data
def load_data() -> tuple[pd.DataFrame, pd.DataFrame]:
    """La simulació és la font única del tauler."""
    matches = simulate()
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


def show_overview(data: pd.DataFrame, teams: pd.DataFrame) -> None:
    """Resum de lliga i classificació normalitzada."""
    with st.container(key="kpis"):
        show_metrics(data)
    left, right = st.columns([1.55, 1], gap="medium")
    with left, st.container(border=True, key="panel_history"):
        if data.Season.nunique() > 1:
            st.subheader("Victòries locals per temporada")
            note('<b style="color:#10998b">●</b> Temporada &nbsp; &nbsp;'
                 '<b style="color:#e18139">━</b> Blocs de fins a 10 temporades')
            chart(charts.home_chart(data))
        else:
            st.subheader("Resultats de la temporada")
            chart(charts.outcome_chart(data))
        note(charts.home_note(data), "summary")
    with right, st.container(border=True, key="panel_ranking"):
        st.subheader("Líders per rendiment")
        note("Punts per partit · Sense mínim de participació")
        st.markdown(charts.ranking_html(teams), unsafe_allow_html=True)
    with st.expander("Classificació completa i evolució dels gols"):
        table(teams, list(LABELS)[:7], 320)
        chart(charts.goals_chart(data))


def show_team_comparison(data: pd.DataFrame, teams: pd.DataFrame) -> None:
    """Comparació temporal i de localia entre equips."""
    options = teams["team"].tolist()
    defaults = [team for team in ["Núvol Blau", "Foc Polar", "Vall Lunar"] if team in options]
    selected = st.multiselect("Equips a comparar", options, default=defaults, max_selections=6)
    if not selected:
        st.info("Selecciona almenys un equip.")
        return
    with st.container(border=True, key="panel_teams"):
        st.subheader("Evolució del rendiment")
        note("Cada punt representa una temporada a Primera. Els buits indiquen absències.")
        chart(charts.team_chart(team_evolution(data), selected))
        comparison = teams[teams.team.isin(selected)].copy()
        comparison.loc[comparison.seasons == 1, "ppg_std"] = float("nan")
        table(comparison, [key for key in list(LABELS)[:11] if key != "points"])
        st.caption("GF i GC són gols a favor i en contra. La desviació típica dels punts "
                   "per partit només es mostra amb dues temporades o més.")


def show_patterns(teams: pd.DataFrame) -> None:
    """Apartats de localia i perfils ofensius/defensius."""
    maximum = int(teams["matches"].max())
    if maximum <= 20:
        minimum = int(teams["matches"].min())
        st.caption(f"Període curt. Es mostren tots els equips (mínim {minimum} partits).")
    else:
        minimum = st.slider(
            "Mínim de partits per mostrar un equip", 20, maximum, min(100, maximum)
        )
    sample = teams.loc[teams.matches >= minimum]
    left, right = st.columns(2)
    with left, st.container(border=True, key="panel_home"):
        st.subheader("Qui suma més a casa que fora?")
        note(f"Els 10 primers de {len(sample)} equips segons la diferència de punts per partit.")
        chart(charts.home_bars(sample))
    with right, st.container(border=True, key="panel_attack"):
        st.subheader("Atac i defensa")
        note("Més amunt, menys gols encaixats. Més a la dreta, més gols marcats.")
        chart(charts.scatter(sample))
    st.caption("El llindar només afecta aquests dos gràfics. Les diferències són descriptives.")


def select_opponents(data: pd.DataFrame) -> tuple[str, str]:
    """Selecciono dos rivals diferents dins del període actiu."""
    teams = sorted(set(data["HomeTeam"]) | set(data["AwayTeam"]))
    default_a = teams.index("Núvol Blau") if "Núvol Blau" in teams else 0
    first, second = st.columns(2)
    team_a = first.selectbox("Primer equip", teams, index=default_a)
    opponents = [team for team in teams if team != team_a]
    preferred_b = "Foc Polar" if "Foc Polar" in opponents else opponents[0]
    if team_a == "Foc Polar" and "Núvol Blau" in opponents:
        preferred_b = "Núvol Blau"
    team_b = second.selectbox(
        "Segon equip", opponents,
        index=opponents.index(preferred_b),
    )
    return team_a, team_b


def show_head_to_head(data: pd.DataFrame) -> None:
    """Explorador de duels directes dins del període actiu."""
    team_a, team_b = select_opponents(data)
    matches, summary = head_to_head(data, team_a, team_b)
    with st.container(key="duelstats"):
        duel_metrics(summary, team_a, team_b)
    if matches.empty:
        st.info("No hi ha enfrontaments entre aquests equips en el període actiu.")
        return
    with st.container(border=True, key="panel_duels"):
        st.subheader("Balanç per temporada")
        note("Només s’inclouen les temporades amb enfrontaments directes.")
        chart(charts.duels_chart(matches, team_a, team_b))
    history = matches[[
        "Season", "Date", "HomeTeam", "AwayTeam", "FTHG", "FTAG", "result_for_a",
    ]].sort_values("Date", ascending=False).copy()
    history.columns = ["Temporada", "Data", "Local", "Visitant", "Gols local",
                       "Gols visitant", "Guanyador"]
    history["Data"] = history["Data"].dt.strftime("%d/%m/%Y")
    st.dataframe(history, hide_index=True, height=320)


def duel_metrics(summary, team_a, team_b):
    """Mostro el balanç des de la perspectiva del primer equip."""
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


def show_stability():
    """Presento la referència sintètica encara que no hi hagi sortides locals."""
    with st.container(border=True, key="panel_stability"):
        st.subheader("Estabilitat de KMeans")
        note("Simulació fixa · 2030-31 a 2049-50 · 1.000 ajustos · Independent del filtre actiu")
        reference = pd.read_json(SRC / "synthetic_stability.json")
        st.markdown(charts.heatmap_html(reference), unsafe_allow_html=True)
        note("ARI mitjà entre les 1.225 parelles de llavors. Un valor d’1 indica que "
             "sempre coincideixen els grups, encara que canviïn els números de les etiquetes.")
        base = reference[reference.scenario == "baseline"].set_index("k")
        note("Coincidències amb la llavor 42 del model base (50 ajustos per valor de k) · "
             + " · ".join(f"<b>k = {k}</b> {int(row.same_as_42)}/50"
                          for k, row in base.iterrows()), "summary")


@st.cache_data(show_spinner=False)
def evaluate(teams):
    """Reutilitzo la validació si es mantenen els equips i les taxes."""
    return evaluate_cluster_counts(teams)


def show_clusters(data: pd.DataFrame, teams: pd.DataFrame) -> None:
    """Entrenament exploratori controlat pel filtre actiu."""
    try:
        evaluation = evaluate(teams)
    except ValueError as error:
        st.info(str(error))
        show_stability()
        return
    best = evaluation.loc[evaluation["silhouette"].idxmax()]
    control, result = st.columns([1, 2])
    clusters = control.slider("Nombre de clústers", 2, 6, 4)
    with result:
        note(f"<b>Millor silueta · k = {int(best.clusters)} ({best.silhouette:.3f})</b>"
             f"<br>{len(teams)} equips del període actiu. Perfils simulats.",
             "summary")
    model = model_clusters(teams, clusters,
                           period=f"{data.Season.min()} a {data.Season.max()}")
    clustered = assign_clusters(teams, model)
    left, right = st.columns([1.18, 1])
    with left, st.container(border=True, key="panel_groups"):
        st.subheader("Perfils dels equips")
        chart(charts.scatter(clustered, clusters=True))
    with right, st.container(border=True, key="panel_scores"):
        st.subheader("Validació del període")
        note("La silueta mesura la separació dels grups. Com més alta, millor.")
        st.dataframe(evaluation.round(3), hide_index=True, column_config={
            "clusters": "k", "silhouette": "Silueta", "inertia": "Inèrcia",
            "smallest_cluster": "Grup mínim"})
        note("KMeans es recalcula amb el filtre actiu. Els nivells s’ordenen per punts "
             "per partit i no prediuen resultats.")
    show_stability()
    with st.expander("Mitjanes dels grups i nivell de cada equip"):
        rates = ["points_per_match", "goals_for_per_match", "goals_against_per_match"]
        table(cluster_profiles(clustered), ["performance_tier", "teams", *rates,
                                            "home_points_per_match", "away_points_per_match"])
        table(clustered, ["team", "performance_tier", "matches", *rates])


def select_period(available: list[str]) -> tuple[str, str]:
    """Conservo el rang personalitzat quan canvien les opcions del selector."""
    state = st.session_state
    previous = state.get("available_seasons")
    if previous != available:
        start, end = state.get("last_period", (available[0], available[-1]))
        if previous and (start, end) == (previous[0], previous[-1]):
            start, end = available[0], available[-1]
        state.period_default = (min(start, available[-1]), min(end, available[-1]))
        state.available_seasons = available
    if len(available) == 1:
        return available[0], available[0]
    period = st.select_slider("Període", options=available, value=state.period_default)
    state.last_period = period
    return period


def header(coverage):
    """El període actiu és visible fins i tot en pantalles estretes."""
    with st.container(key="hero"):
        note("DEMO &nbsp; / &nbsp; DADES SINTÈTIQUES", "eyebrow")
        st.title("Lliga simulada")
        label, button = st.columns([1.2, 4])
        with button.popover("Filtra el període"):
            include_partial = st.toggle("Permetre temporada parcial 2050-51", value=False)
            available = available_seasons(coverage, include_partial)
            if not available:
                st.info("No hi ha temporades disponibles amb aquest filtre.")
                st.stop()
            start, end = select_period(available)
            st.caption("El filtre afecta les sis pestanyes. L’estudi de llavors és fix.")
        period = start if start == end else f"{start} — {end}"
        partial = " · Inclou dades parcials" if end == "2050-51" else ""
        with label:
            note(f"{period}{partial}", "period")
    return available[available.index(start):available.index(end) + 1]


def main() -> None:
    """Construeixo la navegació i aplico un únic filtre temporal global."""
    matches, coverage = load_data()
    selected_seasons = header(coverage)
    start, end = selected_seasons[0], selected_seasons[-1]
    filtered = matches[matches["Season"].isin(selected_seasons)].copy()
    teams = team_period_summary(filtered)
    tabs = st.tabs(["Resum", "Equips", "Duels", "Patrons", "Clústers", "Dades"])
    # Actualitzo la descàrrega abans de dibuixar els gràfics del període nou.
    with tabs[5]:
        st.download_button(
            f"Descarregar CSV sintètic ({len(filtered):,} partits)",
            export_csv(filtered),
            f"synthetic_{start}_{end}.csv", "text/csv", key=f"csv_{start}_{end}",
        )
        note("Clubs i resultats ficticis · Dates en format dia-mes-any al CSV")
        st.dataframe(filtered, hide_index=True, height=460, column_config={
            "Season": "Temporada", "Date": st.column_config.DateColumn("Data", format="DD/MM/YYYY"),
            "HomeTeam": "Local", "AwayTeam": "Visitant", "FTHG": "Gols local",
            "FTAG": "Gols visitant", "FTR": "Resultat"})
        st.caption("H · Victòria local   /   D · Empat   /   A · Victòria visitant")
    with tabs[0]:
        show_overview(filtered, teams)
    with tabs[1]:
        show_team_comparison(filtered, teams)
    with tabs[2]:
        show_head_to_head(filtered)
    with tabs[3]:
        show_patterns(teams)
    with tabs[4]:
        show_clusters(filtered, teams)
    st.caption("Arnau Guerra González  ·  Projecte acadèmic d’IA i Big Data  ·  "
               "Simulació amb dades sintètiques")


if __name__ == "__main__":
    main()
