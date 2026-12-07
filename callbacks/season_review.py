from math import cos, pi, sin

from dash import Input, Output, html
import pandas as pd
import plotly.graph_objects as go

from callbacks.current_season import is_current_season_page, season_filtered_data
from components.colors import DEFAULT_COLOR, TEAM_COLORS
from components.theme import CHART_TEMPLATE
from data.loader import load_data
from data.penalty_tracker import get_current_season_penalties
from data.race_calendar import get_current_season_year
from data.season_review import (
    OUTCOME_GROUPS,
    add_review_columns,
    driver_cards,
    driver_teams,
    feuds,
    plural,
    race_order,
    surname,
)


GROUP_COLORS = {
    "On-track penalty": "#e34948",
    "Grid drop": "#2a78d6",
    "Fine": "#c98500",
    "Warning or reprimand": "#8a63d2",
    "No action": "#1a9e6e",
}
HEAT_SCALE = [[0, "#f1f3f6"], [0.001, "#fbd3c4"], [0.25, "#f7a08a"], [0.5, "#ea5f6f"], [0.75, "#b5267a"], [1, "#6a1b7a"]]
REVIEW_COLORS = {**TEAM_COLORS, "Audi": "#6b7280"}
INK = "#2c3e50"
MUTED = "#6c7a7b"


def get_team_color(team):
    return REVIEW_COLORS.get(team, DEFAULT_COLOR)


def text_on(hex_color):
    channels = [int(hex_color.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    luminance = 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]
    return "#101018" if luminance > 0.2 else "#ffffff"


def rgba(hex_color, alpha):
    r, g, b = (int(hex_color.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r},{g},{b},{alpha})"


def review_figure(message=None):
    fig = go.Figure()
    fig.update_layout(
        template=CHART_TEMPLATE,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color=INK, family="Lato, sans-serif"),
        margin=dict(l=10, r=10, t=10, b=10),
        hoverlabel=dict(bgcolor="#2c3e50", font=dict(color="#ffffff", size=13)),
    )
    if message:
        fig.update_xaxes(visible=False)
        fig.update_yaxes(visible=False)
        fig.add_annotation(text=message, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
                           font=dict(size=16, color=MUTED))
    return fig


def create_hero(df, year):
    numbers = [
        (f"{len(df):,}", "investigations"),
        (f"{int((~df['Group'].isin(['Warning or reprimand', 'No action'])).sum()):,}", "penalties"),
        (f"{int(df['Seconds'].sum()):,}", "seconds lost"),
        (f"{int(df['Grid_Places'].sum()):,}", "grid places"),
        (f"€{df['Fined'].sum() / 1000:,.0f}k", "in fines"),
        (f"{int(df['Points'].sum()):,}", "penalty points"),
    ]
    return [
        html.H1(f"{year} Season Summary", className="sr-title"),
        html.Div([
            html.Div([html.Div(value, className="sr-num"), html.Div(label, className="sr-num-label")])
            for value, label in numbers
        ], className="sr-numbers"),
    ]


def create_legend():
    return html.Div([
        html.Span([html.Span(className="sr-chip", style={"background": GROUP_COLORS[g]}), g], className="sr-legend-item")
        for g in OUTCOME_GROUPS
    ], className="sr-legend")


def create_square(row):
    return html.Span(
        className="sr-sq",
        style={"background": GROUP_COLORS[row["Group"]]},
        title=f"{row['Driver']}: {row['Allegation']} ({row['Outcome']})",
    )


def create_team_row(team, rows):
    ordered = rows.assign(_order=rows["Group"].map(OUTCOME_GROUPS.index)).sort_values("_order")
    return html.Div([
        html.Div(team, className="sr-team-name", style={"borderLeftColor": get_team_color(team)}),
        html.Div([create_square(row) for _, row in ordered.iterrows()], className="sr-squares"),
    ], className="sr-team-row")


def create_story(df, races):
    cards = []
    for number, race in enumerate(races, start=1):
        rows = df[df["Race"] == race]
        teams = sorted(rows.groupby("Team"), key=lambda item: (-len(item[1]), item[0]))
        cards.append(html.Div([
            html.Div([html.Span(f"R{number}", className="sr-round"), html.Span(race, className="sr-race")]),
            html.Div(plural(len(rows), "investigation"), className="sr-race-count"),
            *[create_team_row(team, team_rows) for team, team_rows in teams],
        ], className="sr-race-card"))
    return [create_legend(), html.Div(cards, className="sr-story")]


def heatmap_chart(df, races):
    if df.empty:
        return review_figure("No investigations match the current filters")
    counts = pd.crosstab(df["Driver"], df["Race"]).reindex(columns=races, fill_value=0)
    counts = counts.loc[counts.sum(axis=1).sort_values(ascending=True).index]
    detail = df.groupby(["Driver", "Race"])["Allegation"].agg(
        lambda items: "<br>".join(f"{n}x {name}" for name, n in items.value_counts().items())
    )
    hover = [[detail.get((driver, race), "Clean weekend") for race in races] for driver in counts.index]
    fig = review_figure()
    fig.add_trace(go.Heatmap(
        z=counts.to_numpy(), x=races, y=[f"{surname(d)}  <b>{counts.loc[d].sum()}</b>" for d in counts.index],
        customdata=hover, xgap=3, ygap=3, colorscale=HEAT_SCALE, zmin=0, zmax=max(4, counts.to_numpy().max()),
        text=counts.map(lambda v: v or "").to_numpy(), texttemplate="%{text}", textfont=dict(size=13),
        hovertemplate="<b>%{x}</b><br>%{customdata}<extra>%{y}</extra>", showscale=False,
    ))
    fig.update_layout(height=90 + 27 * len(counts))
    fig.update_xaxes(side="top", tickangle=-55, dtick=1, showgrid=False, zeroline=False)
    fig.update_yaxes(dtick=1, showgrid=False, zeroline=False, automargin=True)
    return fig


def feud_chart(df):
    pairs = feuds(df)
    if not pairs:
        return review_figure("No shared incidents match the current filters")
    all_teams = driver_teams(load_data().loc[lambda d: d["Year"] == get_current_season_year()])
    totals = {}
    rivals = {}
    for (a, b), count in pairs.items():
        for one, other in ((a, b), (b, a)):
            totals[one] = totals.get(one, 0) + count
            rivals.setdefault(one, []).append((count, other))
    drivers = sorted(totals, key=lambda d: (all_teams.get(d, "zz"), d))
    angle = {d: 2 * pi * i / len(drivers) + pi / 2 for i, d in enumerate(drivers)}
    point = {d: (cos(angle[d]), sin(angle[d])) for d in drivers}
    fig = review_figure()
    for (a, b), count in sorted(pairs.items(), key=lambda item: item[1]):
        (x0, y0), (x1, y1) = point[a], point[b]
        steps = [i / 20 for i in range(21)]
        fig.add_trace(go.Scatter(
            x=[(1 - t) ** 2 * x0 + t ** 2 * x1 for t in steps],
            y=[(1 - t) ** 2 * y0 + t ** 2 * y1 for t in steps],
            mode="lines", hoverinfo="skip", showlegend=False,
            line=dict(width=1 + 2.5 * (count - 1), color=INK if count >= 3 else rgba(get_team_color(all_teams.get(a)), 0.3 + 0.25 * count)),
        ))
    fig.add_trace(go.Scatter(
        x=[point[d][0] for d in drivers], y=[point[d][1] for d in drivers], mode="markers", showlegend=False,
        marker=dict(size=[12 + 2 * totals[d] for d in drivers], color=[get_team_color(all_teams.get(d)) for d in drivers],
                    opacity=1, line=dict(color="#ffffff", width=2)),
        opacity=1,
        customdata=[
            f"<b>{d}</b><br>" + "<br>".join(f"{n}x {o}" for n, o in sorted(rivals[d], key=lambda r: (-r[0], r[1]))[:8])
            for d in drivers
        ],
        hovertemplate="%{customdata}<extra></extra>",
    ))
    for d in drivers:
        degrees = angle[d] * 180 / pi % 360
        flip = 90 < degrees < 270
        fig.add_annotation(
            x=1.15 * point[d][0], y=1.15 * point[d][1], text=surname(d), showarrow=False,
            xanchor="right" if flip else "left", yanchor="middle",
            textangle=0, font=dict(size=11, color=INK),
        )
    fig.update_layout(height=560, hovermode="closest")
    fig.update_xaxes(visible=False, range=[-1.65, 1.65])
    fig.update_yaxes(visible=False, range=[-1.25, 1.25])
    return fig


def flow_chart(df, n=9):
    if df.empty:
        return review_figure("No investigations match the current filters")
    top = df["Allegation"].value_counts().head(n).index.tolist()
    flows = df.assign(Offence=df["Allegation"].where(df["Allegation"].isin(top), "Everything else"))
    offences = top + (["Everything else"] if (flows["Offence"] == "Everything else").any() else [])
    groups = [g for g in OUTCOME_GROUPS if (flows["Group"] == g).any()]
    counts = flows.groupby(["Offence", "Group"]).size()
    source, target, value, colors = [], [], [], []
    for (offence, group), count in counts.items():
        source.append(offences.index(offence))
        target.append(len(offences) + groups.index(group))
        value.append(count)
        colors.append(rgba(GROUP_COLORS[group], 0.38))
    fig = review_figure()
    fig.add_trace(go.Sankey(
        arrangement="fixed",
        textfont=dict(color=INK, size=12, shadow="none"),
        node=dict(label=offences + groups, pad=14, thickness=14, line=dict(width=0),
                  color=["#95a5a6"] * len(offences) + [GROUP_COLORS[g] for g in groups],
                  hovertemplate="%{label}: %{value:.0f}<extra></extra>"),
        link=dict(source=source, target=target, value=value, color=colors,
                  hovertemplate="%{source.label} to %{target.label}: %{value:.0f}<extra></extra>"),
    ))
    fig.update_layout(height=560)
    return fig


def create_driver_cards(df):
    cards = []
    for card in driver_cards(df):
        color = get_team_color(card["team"])
        ink = text_on(color)
        grid = f"{card['places']}" + (f" + {card['pit_starts']} pit" if card["pit_starts"] else "")
        stats = [
            (f"{card['seconds']}s", "time"),
            (grid, "grid places"),
            (f"{card['points']}", "points"),
            (f"€{card['fines']:,.0f}", "fines"),
        ]
        cards.append(html.Div([
            html.Div([
                html.Div([
                    html.Div(" ".join(card["driver"].split(" ")[:-1]), className="sr-first"),
                    html.Div(surname(card["driver"]), className="sr-last"),
                    html.Div(card["team"], className="sr-team"),
                ]),
                html.Div(card["count"], className="sr-count"),
            ], className="sr-driver-head", style={"background": color, "color": ink}),
            html.Div([
                html.Div([
                    html.Span(style={"flex": n, "background": GROUP_COLORS[g]}, title=f"{g}: {n}")
                    for g, n in card["groups"].items() if n
                ], className="sr-bar"),
                html.Div([html.Span("Signature move", className="sr-label"),
                          f"{card['offence']}" + (f" ({card['offence_count']}x)" if card["offence_count"] > 1 else "")], className="sr-line"),
                html.Div([html.Span("Worst weekend", className="sr-label"),
                          f"{card['race']} ({card['race_count']})"], className="sr-line"),
                html.Div([
                    html.Div([html.Div(value, className="sr-stat-value"), html.Div(label, className="sr-stat-label")])
                    for value, label in stats
                ], className="sr-stats"),
            ], className="sr-driver-body"),
        ], className="sr-driver"))
    return cards or html.P("No drivers match the current filters.", className="sr-muted")


def create_stripe():
    teams = ["McLaren", "Ferrari", "Red Bull", "Mercedes", "Aston Martin", "Alpine", "Williams", "Racing Bulls", "Cadillac", "Haas", "Audi"]
    return [html.Span(style={"background": get_team_color(team)}) for team in teams]


def register_season_review_callbacks(app):

    @app.callback(
        Output("sr-hero", "children"),
        Output("sr-stripe", "children"),
        Output("sr-story", "children"),
        Output("chart-sr-heat", "figure"),
        Output("chart-sr-feud", "figure"),
        Output("chart-sr-flow", "figure"),
        Output("sr-drivers", "children"),
        Input("url", "pathname"),
        Input("filter-store", "data"),
    )
    def update_season_review(pathname, filters):
        if not is_current_season_page(pathname):
            return None, None, None, review_figure(), review_figure(), review_figure(), None
        year = get_current_season_year()
        races = race_order(get_current_season_penalties(load_data(), year))
        df = add_review_columns(get_current_season_penalties(season_filtered_data(filters), year))
        return (
            create_hero(df, year),
            create_stripe(),
            create_story(df, races),
            heatmap_chart(df, races),
            feud_chart(df),
            flow_chart(df),
            [create_legend(), html.Div(create_driver_cards(df), className="sr-drivers")],
        )
