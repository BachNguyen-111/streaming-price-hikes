"""Build the SQLite database and run the data quality checks.

Reads every review through load_reviews (one schema, UTC dates) and the events
table, then rebuilds data/processed/reviews.db from scratch, so it is safe to
rerun after each new pull.

Usage:
    python src/build_db.py               # rebuild, then validate
    python src/build_db.py --check-only  # validate the existing database
"""

import argparse
import re
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_text import full_text, is_english, mentions_money  # noqa: E402
from load_reviews import load_reviews  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "reviews.db"
SQL = ROOT / "sql"
IN_SCOPE = {"Netflix", "Spotify", "Disney+"}


def prepare_reviews() -> pd.DataFrame:
    df = load_reviews()
    ts = df["review_date"]
    monday = ts.dt.normalize() - pd.to_timedelta(ts.dt.day_of_week, unit="D")
    df["review_ts_utc"] = ts.dt.strftime("%Y-%m-%d %H:%M:%S")
    df["week_start"] = monday.dt.strftime("%Y-%m-%d")
    df["review_date"] = ts.dt.strftime("%Y-%m-%d")
    df["reply_ts_utc"] = df["reply_date"].dt.strftime("%Y-%m-%d %H:%M:%S")
    text = [full_text(t, b) for t, b in zip(df["review_title"].fillna(""), df["review_text"].fillna(""))]
    df["is_english"] = [int(is_english(t)) for t in text]
    df["mentions_money"] = [int(mentions_money(t)) for t in text]
    df["word_count"] = [len(t.split()) for t in text]
    return df.drop(columns="reply_date")


def build(con: sqlite3.Connection) -> None:
    con.executescript((SQL / "schema.sql").read_text(encoding="utf-8"))
    raw = pd.read_csv(ROOT / "data" / "events.csv")

    services = pd.DataFrame({"service": sorted(set(raw["service"]) | IN_SCOPE)})
    services["in_scope"] = services["service"].isin(IN_SCOPE).astype(int)
    services.to_sql("services", con, if_exists="append", index=False)

    event_cols = ["event_id", "service", "event_type", "announce_date", "effective_date"]
    raw[event_cols].drop_duplicates().to_sql("events", con, if_exists="append", index=False)
    price_cols = ["event_id", "plan", "old_price", "new_price", "change_usd", "change_pct", "source_url", "notes"]
    raw.loc[raw["event_type"] == "price_increase", price_cols].to_sql(
        "event_prices", con, if_exists="append", index=False)

    rules = pd.read_csv(ROOT / "data" / "event_rules.csv")
    rules.to_sql("event_rules", con, if_exists="append", index=False)

    reviews = prepare_reviews()
    reviews.to_sql("reviews", con, if_exists="append", index=False, chunksize=50_000)
    con.commit()
    print(f"wrote {len(reviews):,} reviews to {DB.relative_to(ROOT)}")


def validate(con: sqlite3.Connection) -> None:
    text = (SQL / "validate.sql").read_text(encoding="utf-8")
    for name, query in re.findall(r"-- name: (.+?)\n(.+?;)", text, flags=re.DOTALL):
        print(f"\n== {name}")
        result = pd.read_sql_query(query, con)
        print(result.to_string(index=False) if len(result) else "(none)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check-only", action="store_true")
    args = ap.parse_args()
    DB.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute("PRAGMA foreign_keys = ON")
    try:
        if not args.check_only:
            build(con)
        validate(con)
    finally:
        con.close()


if __name__ == "__main__":
    main()
