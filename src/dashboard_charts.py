"""Gràfics interactius i taules compactes del dashboard."""

from html import escape

import altair as alt

from analytics import season_summary
from study import home_rates

TEAL = "#10998b"
ORANGE = "#e18139"
COLORS = [TEAL, "#5579da", ORANGE, "#a66bce", "#cf5975", "#8a953d"]
LEGEND = alt.Legend(orient="bottom", title=None, labelLimit=115, columns=2, offset=8, rowPadding=6)


def season_axis(data):
    """Redueixo les etiquetes visibles sense perdre cap temporada."""
    seasons = sorted(data["season"].unique())
    return alt.X("season:O", title=None, sort=seasons, scale=alt.Scale(domain=seasons),
                 axis=alt.Axis(values=seasons[::max(1, (len(seasons) + 5) // 6)],
                               labelAngle=-30, labelOverlap=True))


def outcome_chart(matches):
    """Mostro els tres resultats possibles fins i tot si algun no s'ha produït."""
    counts = matches.FTR.value_counts().reindex(["H", "D", "A"], fill_value=0)
    labels = ["Victòria local", "Empat", "Victòria visitant"]
    data = counts.reset_index(name="matches")
    data["result"] = labels
    return alt.Chart(data).mark_bar(cornerRadiusEnd=4, size=34).encode(
        y=alt.Y("result:N", sort=labels, title=None),
        x=alt.X("matches:Q", title="Partits", axis=alt.Axis(tickMinStep=1, tickCount=5)),
        color=alt.Color("result:N", legend=None,
                        scale=alt.Scale(domain=labels, range=[TEAL, "#98a6bb", ORANGE])),
        tooltip=[alt.Tooltip("result:N", title="Resultat"),
                 alt.Tooltip("matches:Q", title="Partits")],
    ).properties(height=231)


def home_chart(matches):
    """Les línies horitzontals representen les taxes ponderades per partit."""
    yearly = home_rates(matches, 1).rename(columns={"first": "season"})
    blocks = home_rates(matches)
    yearly["block"] = (yearly.season.str[:4].astype(int) - int(yearly.season.min()[:4])) // 10
    yearly["mean"] = yearly.block.map(blocks.home_win_rate)
    if len(blocks) > 1 and blocks.iloc[-1].seasons == 1:
        yearly.loc[yearly.index[-1], "mean"] = float("nan")
    base = alt.Chart(yearly).encode(x=season_axis(yearly))
    marker = alt.OverlayMarkDef(color=TEAL, filled=True)
    points = base.mark_line(point=marker, color=TEAL, strokeWidth=2.6).encode(
        y=alt.Y("home_win_rate:Q", title=None, scale=alt.Scale(zero=False),
                axis=alt.Axis(format=".1%", tickCount=5)),
        tooltip=[alt.Tooltip("season:O", title="Temporada"),
                 alt.Tooltip("home_win_rate:Q", title="Victòries locals", format=".2%"),
                 alt.Tooltip("home_wins:Q", title="Victòries"),
                 alt.Tooltip("matches:Q", title="Partits")])
    ranges = base.mark_line(color=ORANGE, strokeWidth=3, strokeDash=[6, 3]).encode(
        y=alt.Y("mean:Q", title=None), detail="block:N",
        tooltip=alt.Tooltip("mean:Q", title="Mitjana del bloc", format=".2%"))
    return (ranges + points).properties(height=231)


def home_note(matches):
    """Comparo només blocs complets de deu temporades. Marco l'últim bloc curt."""
    periods = home_rates(matches)
    full = periods[periods.seasons == 10]
    if len(full) >= 2:
        first, last = full.iloc[0], full.iloc[-1]
        change = 100 * (last.home_win_rate - first.home_win_rate)
        return (f"<b>{change:+.2f} punts percentuals</b> · Del {first.home_win_rate:.2%} "
                f"({first['first']} a {first['last']}) al {last.home_win_rate:.2%} "
                f"({last['first']} a {last['last']})").replace(".", ",")
    wins = periods.home_wins.sum()
    return (f"<b>{wins / len(matches):.2%}</b> de victòries locals "
            f"({wins} de {len(matches)} partits)").replace(".", ",")


def goals_chart(matches):
    """Gols en un eix propi, separat dels percentatges."""
    data = season_summary(matches)
    return alt.Chart(data).mark_line(color=TEAL, point=True).encode(
        x=season_axis(data), y=alt.Y("goals_per_match:Q", title="Gols per partit",
                                    scale=alt.Scale(zero=False)),
        tooltip=[alt.Tooltip("season:O", title="Temporada"),
                 alt.Tooltip("goals_per_match:Q", title="Gols / partit", format=".3f")]
    ).properties(height=215)


def team_chart(summary, selected):
    """Una sèrie per tram consecutiu per evitar unir temporades absents."""
    data = summary.loc[summary.team.isin(selected)].copy()
    data["segment"] = data.ppg_change.isna().groupby(data.team).cumsum()
    return alt.Chart(data).mark_line(point=True, strokeWidth=2.4).encode(
        x=season_axis(summary), detail="segment:N",
        y=alt.Y("points_per_match:Q", title="Punts per partit", scale=alt.Scale(zero=False)),
        color=alt.Color("team:N", legend=LEGEND, scale=alt.Scale(domain=selected, range=COLORS)),
        tooltip=[alt.Tooltip("team:N", title="Equip"), alt.Tooltip("season:O", title="Temporada"),
                 alt.Tooltip("points_per_match:Q", title="Punts / partit", format=".3f"),
                 alt.Tooltip("matches:Q", title="Partits")]
    ).properties(height=305)


def duels_chart(matches, first, second):
    """Resultats de cada temporada amb partits com a unitat."""
    data = matches.rename(columns={"Season": "season"})
    return alt.Chart(data).mark_bar(cornerRadiusTopLeft=2, cornerRadiusTopRight=2).encode(
        x=season_axis(data), y=alt.Y("count():Q", title="Partits", axis=alt.Axis(tickMinStep=1)),
        color=alt.Color("result_for_a:N", legend=LEGEND, scale=alt.Scale(
            domain=[first, "Empat", second], range=[TEAL, "#98a6bb", ORANGE])),
        tooltip=[alt.Tooltip("season:O", title="Temporada"),
                 alt.Tooltip("result_for_a:N", title="Resultat"),
                 alt.Tooltip("count():Q", title="Partits")]
    ).properties(height=300)


def home_bars(teams):
    """Ordeno els equips segons la diferència de punts per partit."""
    top = teams.nlargest(10, "home_advantage_ppg")
    return alt.Chart(top).mark_bar(color=TEAL, cornerRadiusEnd=4, size=15).encode(
        y=alt.Y("team:N", sort="-x", title=None),
        x=alt.X("home_advantage_ppg:Q", title="Punts per partit a casa − fora", axis=alt.Axis(
            tickCount=5)),
        tooltip=[alt.Tooltip("team:N", title="Equip"),
                 alt.Tooltip("home_advantage_ppg:Q", title="Diferència", format=".3f"),
                 alt.Tooltip("matches:Q", title="Partits")]
    ).properties(height=300)


def scatter(teams, clusters=False):
    """El detall emergent substitueix les etiquetes que se superposaven."""
    data = teams.copy()
    if clusters:
        data["level"] = "Nivell " + data.performance_tier.astype(str)
        color = alt.Color("level:N", scale=alt.Scale(range=COLORS), legend=LEGEND)
        vertical = alt.Y("points_per_match:Q", title="Punts / partit", scale=alt.Scale(zero=False))
    else:
        color = alt.Color("points_per_match:Q", scale=alt.Scale(scheme="viridis"),
                          legend=alt.Legend(orient="bottom", title="Punts / partit"))
        vertical = alt.Y("goals_against_per_match:Q", title="Gols encaixats / partit",
                         scale=alt.Scale(zero=False, reverse=True))
    return alt.Chart(data).mark_circle(size=118, opacity=.85, stroke="white", strokeWidth=1).encode(
        x=alt.X("goals_for_per_match:Q", scale=alt.Scale(zero=False),
                axis=alt.Axis(tickCount=6), title="Gols marcats / partit"),
        y=vertical, color=color,
        tooltip=[alt.Tooltip(f"{field}:{kind}", title=title, **options)
                 for field, kind, title, options in [
                     ("team", "N", "Equip", {}), ("matches", "Q", "Partits", {}),
                     ("points_per_match", "Q", "Punts / partit", {"format": ".3f"}),
                     ("goals_for_per_match", "Q", "Gols a favor / partit", {"format": ".3f"}),
                     ("goals_against_per_match", "Q", "Gols en contra / partit", {"format": ".3f"})
                 ]]
    ).properties(height=300)


def ranking_html(teams):
    """Sis primers clubs amb el denominador i una escala comuna de 0 a 3."""
    rows = []
    for rank, row in enumerate(teams.head(6).itertuples(), 1):
        ppg = row.points_per_match
        rows.append(f'<div><span>{rank:02}</span><b>{escape(row.team)}</b>'
                    f'<span>{row.matches}</span><span class="track">'
                    f'<i style="width:{ppg / 3:.2%}"></i></span>'
                    f'<span><b>{ppg:.3f}</b></span></div>')
    return ('<div class="ranking"><div><span>#</span><span>Equip</span>'
            '<span>Partits</span><span></span><span>Pts/P</span></div>'
            + "".join(rows) + "</div>")


def heatmap_html(summary):
    """La taula de referència no depèn de l'ordre dels registres."""
    names = {"baseline": "Model base", "without_total_ppg": "Sense punts globals",
             "ppg_and_gap": "Punts i diferència casa–fora", "min_100": "Mínim de 100 partits"}
    scores = summary.pivot(index="scenario", columns="k", values="pairwise_ari")
    rows = []
    for key, name in names.items():
        cells = []
        for k in range(2, 7):
            value = scores.loc[key, k]
            color = "#0e655f" if value >= .95 else "#24776f" if value >= .9 else "#b1ddd5"
            text = "white" if value >= .9 else "#103835"
            cells.append(f'<td style="background:{color};color:{text}">{value:.3f}</td>')
        rows.append(f'<tr><th scope="row">{name}</th>{"".join(cells)}</tr>')
    header = "".join(f"<th>k = {k}</th>" for k in range(2, 7))
    return ('<table class="heat"><thead><tr><th>Variables i mostra</th>' + header +
            '</tr></thead><tbody>' + "".join(rows) + "</tbody></table>")
