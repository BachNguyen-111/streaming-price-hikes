"""Collect English-language Google Play reviews for each service, newest first.

The reviews are worldwide: Google Play ignores the country setting for reviews
(tested 2026-12-21, identical results for us, in, pk, gb and ng) and returns no
country field. Only the language setting filters.

Walks each app's review list from today back to a start date and writes one
JSON object per review to data/raw/google_play/<service>.jsonl, already in the
project's `reviews` schema (see sql/schema.sql). Reviewer names and avatars
are dropped at collection time and never stored.

Dates are written as the scraper returns them: naive wall-clock times in the
collecting machine's time zone (US Eastern for the 2026-12 pulls).
src/load_reviews.py converts them to UTC.

The walk saves its continuation token after every page. Google's tokens expire
after a while, so a resumed run first tries the saved token and, if Google
rejects it, restarts from the newest review; review ids already on disk are
skipped, so a restart re-reads pages but never writes duplicates.

Usage:
    python src/collect_reviews.py                       # all services
    python src/collect_reviews.py --services disneyplus --since 2026-12-01
"""

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path

from google_play_scraper import Sort, reviews
from google_play_scraper.features.reviews import _ContinuationToken

PACKAGES = {
    "netflix": "com.netflix.mediaclient",
    "spotify": "com.spotify.music",
    "disneyplus": "com.disney.disneyplus",
}
SERVICE_NAMES = {"netflix": "Netflix", "spotify": "Spotify", "disneyplus": "Disney+"}

OUT_DIR = Path(__file__).resolve().parent.parent / "data" / "raw" / "google_play"
LANG, COUNTRY = "en", "us"
PAGE_SIZE = 200
PAUSE_SECONDS = 0.5
MAX_EMPTY_PAGES = 3  # consecutive empty pages before we decide the list has ended


def to_row(service: str, r: dict) -> dict:
    """Map a google-play-scraper review to the project's reviews schema."""
    def iso(value):
        return value.isoformat() if isinstance(value, datetime) else None

    return {
        "review_id": r["reviewId"],
        "store": "google_play",
        "service": SERVICE_NAMES[service],
        "review_date": iso(r["at"]),
        "rating": r["score"],
        "review_text": r["content"],
        "app_version": r.get("reviewCreatedVersion") or r.get("appVersion"),
        "thumbs_up": r.get("thumbsUpCount"),
        "developer_reply": r.get("replyContent"),
        "reply_date": iso(r.get("repliedAt")),
    }


def fetch_page(package: str, token):
    """One page of reviews with retries; returns (results, next_token)."""
    for attempt in range(6):
        try:
            if token is None:
                return reviews(package, lang=LANG, country=COUNTRY, sort=Sort.NEWEST, count=PAGE_SIZE)
            return reviews(package, continuation_token=token)
        except Exception as err:  # network errors and Google throttling
            wait = 10 * 2**attempt
            print(f"  retry {attempt + 1} after {type(err).__name__}: waiting {wait}s", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"giving up on {package} after repeated errors")


def load_state(path: Path):
    """Return the saved continuation token and oldest date reached, if any."""
    if not path.exists():
        return None, None
    state = json.loads(path.read_text(encoding="utf-8"))
    token = None
    if state.get("token"):
        token = _ContinuationToken(state["token"], LANG, COUNTRY, Sort.NEWEST, PAGE_SIZE, None, None)
    return token, state.get("oldest")


def collect(service: str, since: datetime) -> None:
    package = PACKAGES[service]
    out_path = OUT_DIR / f"{service}.jsonl"
    state_path = OUT_DIR / f"{service}.state.json"

    seen = set()
    if out_path.exists():
        with out_path.open(encoding="utf-8") as f:
            seen = {json.loads(line)["review_id"] for line in f if line.strip()}
    token, oldest = load_state(state_path)
    if oldest and datetime.fromisoformat(oldest) < since:
        print(f"{service}: already reached {oldest}, skipping", flush=True)
        return
    if token is not None:
        try:
            reviews(package, continuation_token=token)
        except Exception:
            print(f"{service}: saved token expired, restarting from newest (known ids are skipped)", flush=True)
            token = None
            oldest = None

    print(f"{service}: starting with {len(seen)} reviews on disk", flush=True)
    pages = empty = 0
    with out_path.open("a", encoding="utf-8") as out:
        while True:
            results, token = fetch_page(package, token)
            pages += 1
            if not results:
                empty += 1
                if empty >= MAX_EMPTY_PAGES or token is None or token.token is None:
                    print(f"{service}: list ended (empty pages)", flush=True)
                    break
                continue
            empty = 0
            for r in results:
                if r["reviewId"] in seen:
                    continue
                seen.add(r["reviewId"])
                out.write(json.dumps(to_row(service, r), ensure_ascii=False) + "\n")
            out.flush()

            page_oldest = min(r["at"] for r in results)
            if oldest is None or page_oldest.isoformat() < oldest:
                oldest = page_oldest.isoformat()
            state_path.write_text(json.dumps({
                "token": token.token if token else None,
                "oldest": oldest,
                "reviews": len(seen),
                "updated": datetime.now().isoformat(timespec="seconds"),
            }), encoding="utf-8")

            if pages % 50 == 0:
                print(f"{service}: {len(seen)} reviews, oldest {oldest[:10]}", flush=True)
            if page_oldest < since:
                print(f"{service}: reached {oldest[:10]}, done with {len(seen)} reviews", flush=True)
                break
            if token is None or token.token is None:
                print(f"{service}: no more pages, oldest {oldest[:10]}", flush=True)
                break
            time.sleep(PAUSE_SECONDS)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--services", nargs="+", default=list(PACKAGES), choices=list(PACKAGES))
    # Four weeks before the first event in the study window (Spotify 2023-07-24), with margin.
    ap.add_argument("--since", default="2023-06-01")
    args = ap.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    since = datetime.fromisoformat(args.since)
    for service in args.services:
        collect(service, since)


if __name__ == "__main__":
    sys.exit(main())
