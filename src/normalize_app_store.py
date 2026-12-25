"""Convert the App Store pulls to the project's `reviews` schema.

Input: the full Apify pulls in data/raw/app_store/. Netflix and Disney+ have two
pulls each; both are read, newest pull first, and a review in both is kept once.
Pilot and test files are left out: the 2-star test covers one star level only, so
mixing it in would bias the star mix for 2026-10-10 to 2026-10-25.
Output: data/processed/app_store_reviews.jsonl, one review per line, the same
columns as the Google Play files plus `review_title`, which only the App Store
has. Reviewer nicknames are dropped.

Usage:
    python src/normalize_app_store.py
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw" / "app_store"
OUT = ROOT / "data" / "processed" / "app_store_reviews.jsonl"

FILES = {
    "Netflix": ["app_store_netflix_2023-06-01_to_2026-12-22.json",
                "app_store_netflix_2025-12-18_to_2026-12-21.json"],
    "Spotify": ["app_store_spotify_2025-12-18_to_2026-12-21.json"],
    "Disney+": ["app_store_disneyplus_2023-06-01_to_2026-12-22.json",
                "app_store_disneyplus_2025-12-18_to_2026-12-21.json"],
}


def to_row(service: str, r: dict) -> dict:
    return {
        "review_id": str(r["reviewId"]),
        "store": "app_store",
        "service": service,
        "review_date": r["date"].rstrip("Z"),  # UTC, same naive format as Google Play
        "rating": r["score"],
        "review_title": r.get("title") or None,
        "review_text": r.get("text") or "",
        "app_version": r.get("appVersion") or None,
        "thumbs_up": None,  # the actor does not return helpfulness votes
        "developer_reply": r.get("replyText") or None,
        "reply_date": (r.get("replyDate") or "").rstrip("Z") or None,
    }


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    seen, written = set(), 0
    with OUT.open("w", encoding="utf-8") as out:
        for service, names in FILES.items():
            rows = [r for name in names
                    for r in json.loads((RAW / name).read_text(encoding="utf-8"))]
            kept = 0
            for r in rows:
                if r.get("error") or not r.get("reviewId"):
                    continue
                key = (service, str(r["reviewId"]))
                if key in seen:
                    continue
                seen.add(key)
                out.write(json.dumps(to_row(service, r), ensure_ascii=False) + "\n")
                kept += 1
            written += kept
            print(f"{service}: {kept} of {len(rows)} rows kept")
    print(f"wrote {written} rows to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
