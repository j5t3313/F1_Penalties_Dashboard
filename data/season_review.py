from collections import Counter

import pandas as pd


OUTCOME_GROUPS = ["On-track penalty", "Grid drop", "Fine", "Warning or reprimand", "No action"]
OUTCOME_GROUP_MAP = {
    "Grid Penalty": "Grid drop",
    "Fine": "Fine",
    "Warning": "Warning or reprimand",
    "Reprimand": "Warning or reprimand",
    "No Further Action": "No action",
    "Overturned": "No action",
}


def outcome_group(outcomes):
    groups = {OUTCOME_GROUP_MAP.get(o, "On-track penalty") for o in outcomes if o != "Penalty Points"}
    for group in OUTCOME_GROUPS:
        if group in groups:
            return group
    return "No action"


def add_review_columns(df):
    df = df.copy()
    df["Group"] = [outcome_group(outcomes) for outcomes in df["Outcome_List"]]
    df["Grid_Places"] = pd.to_numeric(df["Grid Penalty"], errors="coerce").fillna(0).astype(int)
    df["Pit_Start"] = df["Grid Penalty"].astype(str) == "Pit Lane"
    df["Points"] = df["Penalty Points"].fillna(0).astype(int)
    df["Seconds"] = df["Time Penalty (in seconds)"].fillna(0)
    df["Fined"] = df["Fine"].fillna(0)
    return df


def race_order(season_df):
    return season_df.sort_values("Round")["Race"].drop_duplicates().tolist()


def surname(driver):
    return driver.split(" ")[-1]


def driver_teams(df):
    return df.groupby("Driver")["Team"].agg(lambda teams: teams.mode().iloc[0]).to_dict()


def plural(count, noun):
    return f"{count:,.0f} {noun}" + ("" if count == 1 else "s")


def feuds(df):
    pairs = Counter()
    for driver, others in zip(df["Driver"], df["Incident_List"]):
        for other in others:
            if other != driver:
                pairs[tuple(sorted((driver, other)))] += 1
    return pairs


def driver_cards(df):
    if df.empty:
        return []
    teams = driver_teams(df)
    cards = []
    for driver, rows in df.groupby("Driver"):
        offences = rows["Allegation"].value_counts()
        races = rows["Race"].value_counts()
        cards.append({
            "driver": driver,
            "team": teams[driver],
            "count": len(rows),
            "offence": offences.index[0],
            "offence_count": int(offences.iloc[0]),
            "race": races.index[0],
            "race_count": int(races.iloc[0]),
            "groups": rows["Group"].value_counts().reindex(OUTCOME_GROUPS, fill_value=0).to_dict(),
            "seconds": int(rows["Seconds"].sum()),
            "places": int(rows["Grid_Places"].sum()),
            "pit_starts": int(rows["Pit_Start"].sum()),
            "points": int(rows["Points"].sum()),
            "fines": float(rows["Fined"].sum()),
        })
    return sorted(cards, key=lambda card: (-card["count"], card["driver"]))
