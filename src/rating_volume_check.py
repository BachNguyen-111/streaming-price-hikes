"""Check each App Store event window for steps in the number of new star ratings.

A sudden, lasting jump in new ratings a day suggests that the app switched an
in-app "rate this app" prompt on or off (inferred, not confirmed). That changes
who writes reviews, so the price-complaint share can move with no change in
opinion. Only rating counts are used here, never the average star rating.

Input: data/raw/wayback/app_store_rating_counts.csv (src/wayback_ratings.py) and
the study_events view in reviews.db.
Output: new ratings a day for each week of every Netflix and Disney+ event window.
Counts are interpolated linearly between snapshots, so a step is only dated to
the gap between the two snapshots around it.

Usage:
    python src/rating_volume_check.py
"""

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
COUNTS = ROOT / "data" / "raw" / "wayback" / "app_store_rating_counts.csv"
DB = ROOT / "data" / "processed" / "reviews.db"
APPS = {"Netflix": "netflix", "Disney+": "disneyplus"}


def load_counts() -> pd.DataFrame:
    df = pd.read_csv(COUNTS, usecols=["app", "snapshot_utc", "rating_count", "status"])
    df = df[df["status"] == "ok"].copy()
    df["snapshot_utc"] = pd.to_datetime(df["snapshot_utc"])
    return df.drop_duplicates(["app", "snapshot_utc"]).sort_values(["app", "snapshot_utc"])


def weekly_new_ratings(counts: pd.Series, day0: pd.Timestamp) -> list[int]:
    """New ratings a day in each of the 12 weeks from day -28 to day +55."""
    edges = [day0 + pd.Timedelta(days=d) for d in range(-28, 57, 7)]
    filled = counts.reindex(counts.index.union(edges)).interpolate("time")
    return [round((filled[b] - filled[a]) / 7) for a, b in zip(edges, edges[1:])]


def main() -> None:
    df = load_counts()
    con = sqlite3.connect(DB)
    events = pd.read_sql_query("SELECT event_id, service, day0 FROM study_events ORDER BY day0", con)
    con.close()
    rows = []
    for e in events[events["service"].isin(APPS)].itertuples():
        counts = df[df["app"] == APPS[e.service]].set_index("snapshot_utc")["rating_count"].astype(float)
        weeks = weekly_new_ratings(counts, pd.Timestamp(e.day0, tz="UTC"))
        rows.append([e.event_id, e.day0] + weeks)
    cols = ["event_id", "day0"] + [f"w{w:+d}" for w in list(range(-4, 0)) + list(range(1, 9))]
    print(pd.DataFrame(rows, columns=cols).to_string(index=False))


if __name__ == "__main__":
    main()
