"""Compare the Haiku tags with the reference labels of a 300-review sample.

The reference labels were written by a larger AI model (Claude Opus 5.6), not by a
person, so the results are AGREEMENT between two AI models. Both come from the same
company and can share mistakes, so true accuracy may be lower.

The sample over-represents reviews that mention money, so each review is weighted by
how many reviews it stands for. Precision: of the reviews Haiku tags as X, the share
the reference also marks as X. Recall: of the reviews the reference marks as X, the
share Haiku finds.

The 95% ranges are Wilson intervals on the effective sample size, which is smaller
than the raw count because the weights are unequal.

Round 1 was read while improving the prompt, so only round 2 is a fair test of v2.

Usage: python src/check_tags.py --round 2 --version v2
"""

import argparse
import math
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
LABELS = ROOT / "data" / "processed" / "labels"
TAGS = ROOT / "data" / "processed" / "tags"
Z = 1.96


def weighted_share(hit: pd.Series, weight: pd.Series) -> dict:
    """Weighted share of hits with a 95% Wilson interval."""
    if hit.empty:
        return {"share": math.nan, "low": math.nan, "high": math.nan, "hits": 0, "n": 0}
    p = (hit * weight).sum() / weight.sum()
    n_eff = weight.sum() ** 2 / (weight**2).sum()
    center = (p + Z**2 / (2 * n_eff)) / (1 + Z**2 / n_eff)
    half = Z / (1 + Z**2 / n_eff) * math.sqrt(p * (1 - p) / n_eff + Z**2 / (4 * n_eff**2))
    return {"share": p, "low": center - half, "high": center + half, "hits": int(hit.sum()), "n": len(hit)}


def show(name: str, r: dict) -> None:
    print(f"  {name:<10} {r['share']:6.1%}  (95% range {r['low']:.1%} to {r['high']:.1%}; {r['hits']} of {r['n']} reviews)")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--round", type=int, choices=[1, 2], default=2)
    ap.add_argument("--version", default="v2", help="prompt version")
    args = ap.parse_args()
    suffix, name = ("", "labels") if args.round == 1 else ("_2", "labels2")

    key = pd.read_csv(LABELS / f"label_key{suffix}.csv", dtype={"review_id": str})
    ref = pd.read_csv(LABELS / f"ai_labels{suffix}.csv").merge(key, on="label_id", validate="1:1")
    tags = pd.read_csv(TAGS / f"{name}_{args.version}.csv", dtype={"review_id": str})
    df = ref.merge(tags, on=["service", "review_id"], suffixes=("_ref", "_tag"), validate="1:1")
    print(f"{len(df)} of {len(ref)} labeled reviews have tags")

    for col in ("price_complaint", "mentions_cancel"):
        r, t, w = df[f"{col}_ref"], df[f"{col}_tag"], df["weight"]
        print(f"\n{col}")
        show("precision", weighted_share(r[t == 1], w[t == 1]))
        show("recall", weighted_share(t[r == 1], w[r == 1]))
        clear = df["borderline"] == 0
        same = r == t
        print(f"  disagreements: {(~same).sum()}, of which {(~same & ~clear).sum()} on borderline reviews")
        print("  to read:", ", ".join(df.loc[~same, "label_id"]) or "none")
    print()
    show("topic", weighted_share((df["topic_ref"] == df["topic_tag"]).astype(int), df["weight"]))


if __name__ == "__main__":
    main()
