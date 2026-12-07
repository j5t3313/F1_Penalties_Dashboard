import dash_bootstrap_components as dbc
from dash import html, dcc
from data.race_calendar import get_current_season_year, is_season_complete
from callbacks.outstanding import create_outstanding_section


def create_stat_card(title, value_id):
    return dbc.Card([
        dbc.CardBody([
            html.H6(title, className="card-subtitle mb-2 text-muted"),
            html.H3(id=value_id, className="card-title mb-0"),
        ])
    ], className="h-100")


def create_header(title):
    return dbc.Row([
        dbc.Col([
            html.H4(title, className="mb-2"),
            html.Div(id="cs-next-race", className="text-muted mb-4"),
        ], xs=12),
    ])


def create_active_points_section(title):
    return html.Div([
        html.H5(title, className="mt-2 mb-3"),

        dbc.Row([
            dbc.Col(
                create_stat_card("Closest to Ban", "cs-stat-closest"),
                xs=6, md=3, className="mb-3",
            ),
            dbc.Col(
                create_stat_card("Highest Active Points", "cs-stat-highest"),
                xs=6, md=3, className="mb-3",
            ),
            dbc.Col(
                create_stat_card("Expiring in 30 Days", "cs-stat-expiring"),
                xs=6, md=3, className="mb-3",
            ),
            dbc.Col(
                create_stat_card("Total Active on Grid", "cs-stat-total"),
                xs=6, md=3, className="mb-3",
            ),
        ], className="mb-4"),

        dbc.Row([
            dbc.Col([
                dcc.Graph(id="chart-cs-active-pp", config={"displayModeBar": False}),
            ], xs=12, className="mb-4"),
        ]),

        dbc.Row([
            dbc.Col([
                html.H5("Expiring Soon", className="mt-2 mb-3"),
                html.Div(id="cs-expiring-table"),
            ], xs=12, className="mb-4"),
        ]),
    ])


def create_chapter(title, subtitle, children):
    return html.Section([html.H2(title), html.P(subtitle, className="sr-sub")] + children, className="sr-section")


def create_review_section():
    graph_config = {"displayModeBar": False}
    return html.Div([
        html.Div(id="sr-hero", className="sr-hero"),
        html.Div(id="sr-stripe", className="sr-stripe"),
        create_chapter("How It Happened", "Each race by team, one square per investigation. Scroll sideways through the season.", [
            html.Div(id="sr-story"),
        ]),
        create_chapter("Go Digging", "Hover or tap anything.", [
            html.H3("Who got in trouble where"),
            html.P("Darker means a worse weekend.", className="sr-sub"),
            html.Div(dcc.Graph(id="chart-sr-heat", config=graph_config), className="sr-scroll"),
            html.Div([
                html.Div([
                    html.H3("Who tangled with whom"),
                    html.P("Lines join drivers in the same investigation. Thick dark lines mean three or more.", className="sr-sub"),
                    dcc.Graph(id="chart-sr-feud", config=graph_config),
                ]),
                html.Div([
                    html.H3("What it cost them"),
                    html.P("From the offence to the outcome.", className="sr-sub"),
                    dcc.Graph(id="chart-sr-flow", config=graph_config),
                ]),
            ], className="sr-pair"),
        ]),
        create_chapter("Report Cards", "Every driver's permanent record, worst first.", [
            html.Div(id="sr-drivers"),
        ]),
    ], className="sr")


def create_allegations_section():
    return html.Div([
        html.H5("Season Allegations", className="mt-2 mb-3"),

        dbc.Row([
            dbc.Col([
                dcc.Graph(id="chart-cs-season-leaderboard", config={"displayModeBar": False}),
            ], xs=12, lg=6, className="mb-4"),
            dbc.Col([
                dcc.Graph(id="chart-cs-team-penalties", config={"displayModeBar": False}),
            ], xs=12, lg=6, className="mb-4"),
        ]),

        dbc.Row([
            dbc.Col([
                dcc.Graph(id="chart-cs-allegations", config={"displayModeBar": False}),
            ], xs=12, className="mb-4"),
        ]),
    ])


def create_race_log_section():
    return dbc.Row([
        dbc.Col([
            html.H5("Race-by-Race Log", className="mt-2 mb-3"),
            html.Div(id="cs-race-log"),
        ], xs=12, className="mb-4"),
    ])


def create_layout():
    year = get_current_season_year()
    if is_season_complete(year):
        sections = [
            create_review_section(),
        ]
    else:
        sections = [
            create_header(f"{year} Season"),
            create_active_points_section("Active Penalty Points"),
            html.Hr(),
            create_allegations_section(),
        ]
    return dbc.Container(
        sections + [create_race_log_section(), create_outstanding_section()],
        fluid=True, className="py-3",
    )
