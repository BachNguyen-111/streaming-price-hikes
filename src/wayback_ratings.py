"""Collect all-time App Store rating counts from Wayback Machine snapshots.

Each archived copy of an app's US App Store page carries the exact all-time
rating count in its JSON-LD block (aggregateRating.reviewCount). The difference
between two snapshots, divided by the hours between them, estimates how many
new star ratings arrived per day. Two uses: the App Store gap for Spotify, whose
review history could only be pulled back to 2026-10-25, and dating the steps in
Netflix and Disney+ rating volume that may come from in-app rating prompts.

Only the count and the rounded average are kept. Archived pages also show a few
reviews with nicknames; those are never parsed or stored.

Usage:
    python src/wayback_ratings.py            # collect or resume
    python src/wayback_ratings.py --from 20230601 --to 20251119 --apps netflix disneyplus
"""

import argparse
import csv
import gzip
import json
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

APPS = {
    "netflix": "apps.apple.com/us/app/netflix/id363590051",
    "spotify": "apps.apple.com/us/app/spotify-music-and-podcasts/id324684580",
    "disneyplus": "apps.apple.com/us/app/disney/id1446075923",
}

OUT = Path(__file__).resolve().parent.parent / "data" / "raw" / "wayback" / "app_store_rating_counts.csv"
FIELDS = ["app", "snapshot_utc", "rating_count", "rating_value", "status", "archive_url"]
USER_AGENT = "streaming-price-hikes research script (python urllib)"
PAUSE_SECONDS = 1.5

RATING_RE = re.compile(
    r'"aggregateRating"\s*:\s*\{[^}]*?"ratingValue"\s*:\s*([\d.]+)[^}]*?"reviewCount"\s*:\s*(\d+)'
)


def http_get(url: str, tries: int = 5) -> bytes:
    """GET with retries and exponential backoff for rate limits and server errors."""
    for attempt in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=90) as resp:
                return resp.read()
        except urllib.error.HTTPError as err:
            if err.code not in (429, 500, 502, 503, 504) or attempt == tries - 1:
                raise
        except (urllib.error.URLError, TimeoutError):
            if attempt == tries - 1:
                raise
        time.sleep(5 * 2**attempt)
    raise RuntimeError("unreachable")


def list_snapshots(page: str, start: str, end: str) -> list[tuple[str, str]]:
    """One successful snapshot per day: (timestamp, original URL)."""
    url = (
        "https://web.archive.org/cdx/search/cdx?url=" + page
        + f"&from={start}&to={end}&output=json&filter=statuscode:200&collapse=timestamp:8"
    )
    rows = json.loads(http_get(url).decode("utf-8"))
    return [(r[1], r[2]) for r in rows[1:]]


def parse_rating(raw: bytes) -> tuple[str, str]:
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    match = RATING_RE.search(raw.decode("utf-8", "replace"))
    return (match.group(2), match.group(1)) if match else ("", "")


def done_keys() -> set[tuple[str, str]]:
    if not OUT.exists():
        return set()
    with OUT.open(encoding="utf-8", newline="") as f:
        return {(r["app"], r["snapshot_utc"]) for r in csv.DictReader(f) if r["status"] == "ok"}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--from", dest="start", default="20251120")
    ap.add_argument("--to", dest="end", default="20261220")
    ap.add_argument("--apps", nargs="+", choices=list(APPS), default=list(APPS))
    args = ap.parse_args()

    OUT.parent.mkdir(parents=True, exist_ok=True)
    seen = done_keys()
    new_file = not OUT.exists()
    with OUT.open("a", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        if new_file:
            writer.writeheader()
        for app in args.apps:
            page = APPS[app]
            snaps = list_snapshots(page, args.start, args.end)
            print(f"{app}: {len(snaps)} daily snapshots", flush=True)
            for ts, original in snaps:
                when = datetime.strptime(ts, "%Y%m%d%H%M%S").replace(tzinfo=timezone.utc).isoformat()
                if (app, when) in seen:
                    continue
                archive_url = f"https://web.archive.org/web/{ts}id_/{original}"
                try:
                    count, value = parse_rating(http_get(archive_url))
                    status = "ok" if count else "no_rating_field"
                except Exception as err:  # keep going; failed rows are retried on the next run
                    count, value, status = "", "", f"error: {type(err).__name__}"
                writer.writerow({"app": app, "snapshot_utc": when, "rating_count": count,
                                 "rating_value": value, "status": status, "archive_url": archive_url})
                f.flush()
                time.sleep(PAUSE_SECONDS)
    print("done", flush=True)


if __name__ == "__main__":
    sys.exit(main())
