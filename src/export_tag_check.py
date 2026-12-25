"""Write one CSV for reading the test tags next to the review text.

Rows: the 300 reviews of the second label sample, disagreements first. Dates and star ratings are left out on
purpose: the model did not see them, and nobody should see tags over time before the
tagging method is fixed.

The file holds review text, so it stays in data/processed (gitignored).

Usage: python src/export_tag_check.py
"""

import pandas as pd

from tag_reviews import LABEL_DIR, LABEL_KEY_2, OUT_DIR, PROMPT_VERSION, ROOT, load_set

TAGS = ["price_complaint", "topic", "mentions_cancel"]
KEY = ["service", "review_id"]


def load_tagged(name: str) -> pd.DataFrame:
    tags = pd.read_csv(OUT_DIR / f"{name}_{PROMPT_VERSION}.csv", dtype={"review_id": str})
    tags = tags[KEY + TAGS].rename(columns={t: f"{t}_haiku" for t in TAGS})
    return load_set(name)[KEY + ["text"]].merge(tags, on=KEY, how="left", validate="1:1").assign(set=name)


def main() -> None:
    ref = pd.read_csv(LABEL_KEY_2, dtype={"review_id": str}).merge(
        pd.read_csv(LABEL_DIR / "ai_labels_2.csv"), on="label_id", validate="1:1")
    ref = ref[KEY + ["label_id", "borderline"] + TAGS].rename(columns={t: f"{t}_ref" for t in TAGS})

    labels = load_tagged("labels2").merge(ref, on=KEY, how="left", validate="1:1")
    differs = pd.Series("", index=labels.index)
    for t in TAGS:
        differs += (labels[f"{t}_haiku"] != labels[f"{t}_ref"]).map({True: f"{t} ", False: ""})
    labels["differs_on"] = differs.str.strip()
    # price_complaint is the tag the study depends on, so its disagreements come first
    order = pd.DataFrame({"price": ~labels["differs_on"].str.contains("price_complaint"),
                          "same": labels["differs_on"] == "", "id": labels["label_id"]})
    df = labels.loc[order.sort_values(["price", "same", "id"]).index].reset_index(drop=True)
    # Excel would run a cell that starts with one of these as a formula
    df["text"] = df["text"].where(~df["text"].str.match(r"[=+\-@]"), "'" + df["text"])
    cols = ["set", "label_id", "service", "text", "differs_on"]
    cols += [f"{t}_{side}" for t in TAGS for side in ("haiku", "ref")] + ["borderline", "review_id"]
    for c in df.columns.intersection([f"{t}_{s}" for t in TAGS if t != "topic" for s in ("haiku", "ref")] + ["borderline"]):
        df[c] = df[c].astype("Int64")  # whole numbers, blank where there is no label

    out = OUT_DIR / f"tag_check_{PROMPT_VERSION}.csv"
    df[cols].to_csv(out, index=False, encoding="utf-8-sig")  # the BOM makes Excel read it as UTF-8
    print(f"wrote {len(df)} rows to {out.relative_to(ROOT)}; {(labels['differs_on'] != '').sum()} of {len(labels)} "
          f"labeled reviews differ on at least one tag")


if __name__ == "__main__":
    main()
