"""Load Google Play and App Store reviews into one DataFrame with UTC dates.

Time zones differ by source:
- google-play-scraper turns Google's Unix timestamps into naive datetimes in the
  collecting machine's local zone (datetime.fromtimestamp). The pulls ran on a
  machine set to US Eastern time, so raw Google Play dates are America/New_York
  wall-clock times, including daylight saving.
- App Store dates from the Apify actor are UTC.
This module converts everything to UTC so the two stores line up week by week.

Usage:
    from load_reviews import load_reviews
    df = load_reviews()
"""

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
GOOGLE_PLAY_DIR = ROOT / "data" / "raw" / "google_play"
APP_STORE_FILE = ROOT / "data" / "processed" / "app_store_reviews.jsonl"
GOOGLE_PLAY_LOCAL_TZ = "America/New_York"

COLUMNS = ["review_id", "store", "service", "review_date", "rating", "review_title",
           "review_text", "app_version", "thumbs_up", "developer_reply", "reply_date"]


def _read_jsonl(path: Path) -> pd.DataFrame:
    rows = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                pass  # blank line, or a half-written last line while a pull is running
    return pd.DataFrame(rows)


def _local_to_utc(series: pd.Series) -> pd.Series:
    """Naive Eastern wall-clock times to UTC. The repeated hour when clocks go back
    is read as the first occurrence (DST); the skipped hour cannot occur."""
    ts = pd.to_datetime(series, errors="coerce")
    return ts.dt.tz_localize(GOOGLE_PLAY_LOCAL_TZ, ambiguous=True, nonexistent="shift_forward").dt.tz_convert("UTC")


def load_reviews(stores=("google_play", "app_store")) -> pd.DataFrame:
    frames = []
    if "google_play" in stores:
        for path in sorted(GOOGLE_PLAY_DIR.glob("*.jsonl")):
            gp = _read_jsonl(path)
            gp["review_date"] = _local_to_utc(gp["review_date"])
            gp["reply_date"] = _local_to_utc(gp["reply_date"])
            frames.append(gp)
    if "app_store" in stores and APP_STORE_FILE.exists():
        ap = _read_jsonl(APP_STORE_FILE)
        ap["review_date"] = pd.to_datetime(ap["review_date"]).dt.tz_localize("UTC")
        ap["reply_date"] = pd.to_datetime(ap["reply_date"]).dt.tz_localize("UTC")
        frames.append(ap)

    df = pd.concat(frames, ignore_index=True)
    for col in COLUMNS:
        if col not in df:
            df[col] = None  # e.g. review_title, which Google Play does not have
    df = df[COLUMNS].drop_duplicates(subset=["store", "service", "review_id"])
    return df.reset_index(drop=True)


if __name__ == "__main__":
    data = load_reviews()
    print(data.groupby(["store", "service"]).size().rename("reviews"))
