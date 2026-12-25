"""Draw the 300-review sample for blind labeling.

Population: English App Store reviews (US) of Netflix and Disney+, the main dataset.

Why blind: if the labeler knows a review was written the week after a price
increase, they are more likely to read it as a price complaint. The label sheet
therefore hides everything that reveals time or context: date, app version,
store, service, rating and developer reply. Those stay in a separate key file
that is joined back only after labeling is finished.

Why stratified: price complaints are a small share of all reviews, so a plain
random 300 would hold only a handful of them and recall for the price topic
could not be measured. Half the sample comes from reviews that match a broad
money keyword list and half from reviews that do not. Each row's sampling
weight (stratum size divided by rows drawn from it) is kept in the key file, so
precision and recall can be weighted back to the whole population.

Outputs (gitignored, under data/processed/labels/):
    label_sheet.csv   label_id, review, plus empty columns to fill in:
                      price_complaint, topic, mentions_cancel, notes
                      (definitions in reports/01_labeling_guide.md)
    label_key.csv     label_id, store, service, review_id, stratum, weight

Round 2 (files ending in _2, ids M001 to M300) is a second sample that shares no
review with round 1. It is needed because the tagging prompt was improved after
reading its mistakes on round 1, so testing it on round 1 again would look too good.

Usage:
    python src/make_label_sample.py            # refuses to overwrite an existing sheet
    python src/make_label_sample.py --round 2  # the second sample
    python src/make_label_sample.py --force    # redraw; any labels already typed are lost
"""

import argparse
import csv
import sqlite3
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from clean_text import full_text  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "processed" / "reviews.db"
OUT_DIR = ROOT / "data" / "processed" / "labels"
SEED = 20261221
PER_STRATUM = 150

QUERY = """
SELECT store, service, review_id, review_title, review_text, mentions_money
FROM reviews
WHERE store = 'app_store' AND service IN ('Netflix', 'Disney+')
  AND is_english = 1 AND word_count > 0
ORDER BY service, review_id
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--round", type=int, choices=[1, 2], default=1)
    args = ap.parse_args()
    suffix, prefix, seed = ("", "L", SEED) if args.round == 1 else ("_2", "M", SEED + 1)
    sheet_path = OUT_DIR / f"label_sheet{suffix}.csv"
    if sheet_path.exists() and not args.force:
        sys.exit(f"{sheet_path} already exists; use --force to redraw it and lose any labels")

    con = sqlite3.connect(DB)
    df = pd.read_sql_query(QUERY, con)
    con.close()
    if args.round == 2:
        used = pd.read_csv(OUT_DIR / "label_key.csv", dtype={"review_id": str})
        df = df[~(df["service"] + df["review_id"].astype(str)).isin(used["service"] + used["review_id"])]
    df["review"] = [full_text(t, b) for t, b in zip(df["review_title"].fillna(""), df["review_text"].fillna(""))]
    df["stratum"] = df["mentions_money"].map({1: "money_keyword", 0: "other"})

    parts = []
    for stratum, group in df.groupby("stratum"):
        drawn = group.sample(n=min(PER_STRATUM, len(group)), random_state=seed)
        parts.append(drawn.assign(weight=len(group) / len(drawn)))
        print(f"{stratum}: {len(group)} reviews in population, {len(drawn)} drawn")

    sample = pd.concat(parts).sample(frac=1, random_state=seed).reset_index(drop=True)
    sample["label_id"] = [f"{prefix}{i:03d}" for i in range(1, len(sample) + 1)]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    sheet = sample[["label_id", "review"]].assign(price_complaint="", topic="", mentions_cancel="", notes="")
    sheet.to_csv(sheet_path, index=False, quoting=csv.QUOTE_NONNUMERIC, encoding="utf-8-sig")
    key = sample[["label_id", "store", "service", "review_id", "stratum", "weight"]]
    key.to_csv(OUT_DIR / f"label_key{suffix}.csv", index=False, encoding="utf-8")
    print(f"wrote {len(sample)} rows to {OUT_DIR.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
